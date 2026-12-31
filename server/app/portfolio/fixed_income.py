"""Fixed income of a portfolio: papers, what was applied and redeemed, and what they are worth.

The report of B3 with the movements has no rate, so the value of a paper comes from the best
source available: what B3 informed, the rate the person told, the rate seen in the value of B3
or in earlier redemptions of the same paper, or only what was applied. ADR-0014 explains the choice and its errors.
"""

import re
from bisect import bisect_left
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum
from itertools import accumulate
from math import exp, expm1, log, log1p

from app.market_data.calendar import sessions_between
from app.portfolio.fixed_income_tax import RedemptionTax, estimate_tax
from app.portfolio.off_exchange import (
    VALUE_DELAY,
    Debtor,
    Guarantee,
    IdleMoney,
    IdleReason,
    OffExchangeClass,
    OffExchangeDay,
    OffExchangePosition,
    ValueBasis,
)

_ZERO = Decimal(0)
_CENT = Decimal("0.01")
_BUSINESS_DAYS = 252
# Feriados seguidos, no máximo: além disso, falta CDI no começo da aplicação.
_CDI_GAP = timedelta(days=10)
# Fora desta faixa, o preço de resgate tem multa, deságio ou outro índice por trás.
_PLAUSIBLE_CDI_SHARE = (0.5, 1.5)
# Resgates do mesmo papel que discordam mais que isto indicam taxa que muda com o tempo.
_SHARE_TOLERANCE = 0.02
# O valor da B3 vem em centavos e com data só do arquivo: em prazo curto, um centavo ou um dia
# mudam a taxa deduzida.
_MIN_REPORT_DAYS = 20
_MAX_REPORT_ERROR = 0.01


class PaperKind(StrEnum):
    CDB = "cdb"
    RDB = "rdb"
    LC = "lc"
    LCI = "lci"
    LCA = "lca"
    LCD = "lcd"
    LIG = "lig"
    LF = "lf"
    CRI = "cri"
    CRA = "cra"
    DEBENTURE = "debenture"
    TREASURY = "treasury"
    OTHER = "other"


# Quem resgata é o próprio banco, pela curva do papel. Nos demais há preço de mercado.
_REDEEMED_BY_ISSUER = {PaperKind.CDB, PaperKind.RDB, PaperKind.LC, PaperKind.LCI, PaperKind.LCA}

_FGC = {PaperKind.CDB, PaperKind.RDB, PaperKind.LC, PaperKind.LCI, PaperKind.LCA, PaperKind.LCD}
_OWED_BY_BANK = _FGC | {PaperKind.LIG, PaperKind.LF}
# Renda+ e Educa+ só podem ser vendidos depois de 60 dias da compra.
# https://borainvestir.b3.com.br/tipos-de-investimentos/renda-fixa/tesouro-direto/como-analisar-a-liquidez-dos-diferentes-titulos-do-tesouro-direto/
_LOCKED_TREASURY = re.compile(r"\b(renda|educa)\s?\+", re.IGNORECASE)
_LOCKED_FOR = timedelta(days=60)


class Indexer(StrEnum):
    CDI = "cdi"  # percentual do CDI
    CDI_PLUS = "cdi_plus"  # CDI mais uma taxa ao ano
    PREFIXED = "prefixed"
    SELIC = "selic"  # Selic mais uma taxa ao ano
    IPCA = "ipca"
    OTHER = "other"


class MovementKind(StrEnum):
    APPLICATION = "application"
    OPENING = "opening"  # "tenho este papel", sem a história
    REDEMPTION = "redemption"
    SALE = "sale"  # vendido a outra pessoa, a preço de mercado
    INTEREST = "interest"

    @property
    def is_exit(self) -> bool:
        return self in (MovementKind.REDEMPTION, MovementKind.SALE)


# Ordem dentro do mesmo dia: a Posição da B3 já inclui os movimentos do dia.
_SAME_DAY = {
    MovementKind.APPLICATION: 0,
    MovementKind.INTEREST: 1,
    MovementKind.REDEMPTION: 2,
    MovementKind.SALE: 2,
    MovementKind.OPENING: 3,
}


class RateSource(StrEnum):
    """Where the rate used in an estimate comes from."""

    INFORMED = "informed"  # the person told it
    REPORT = "report"  # deduced from the value B3 informed
    REDEMPTIONS = "redemptions"  # deduced from earlier redemptions of the paper


class CostReason(StrEnum):
    """Why a paper is shown by the amount applied."""

    RATE_UNKNOWN = "rate_unknown"
    INDEX_NOT_AVAILABLE = "index_not_available"
    CDI_MISSING = "cdi_missing"


@dataclass(frozen=True, slots=True, kw_only=True)
class Paper:
    """One paper and its terms.

    Attributes:
        code: Code at B3, or the name of a Tesouro bond.
        rate: Percent of the CDI for ``cdi``; percent a year for the others.
    """

    code: str
    kind: PaperKind
    issuer: str | None = None
    indexer: Indexer | None = None
    rate: Decimal | None = None
    issued_on: date | None = None
    maturity_date: date | None = None
    liquidity: str | None = None
    id: str | None = None

    @property
    def label(self) -> str:
        if self.kind is PaperKind.TREASURY:
            return self.code.title().replace("Ipca", "IPCA").replace("Igpm", "IGPM")
        return {PaperKind.DEBENTURE: "Debênture", PaperKind.OTHER: "Renda fixa"}.get(
            self.kind, self.kind.upper()
        )

    @property
    def name(self) -> str:
        has_issuer = self.issuer and self.kind is not PaperKind.TREASURY
        return f"{self.label} {self.issuer}" if has_issuer else self.label

    @property
    def debtor(self) -> Debtor:
        if self.kind is PaperKind.TREASURY:
            return Debtor.GOVERNMENT
        return Debtor.BANK if self.kind in _OWED_BY_BANK else Debtor.COMPANY

    @property
    def guarantee(self) -> Guarantee:
        if self.kind is PaperKind.TREASURY:
            return Guarantee.GOVERNMENT
        return Guarantee.FGC if self.kind in _FGC else Guarantee.NONE

    def filled_with(self, other: "Paper") -> "Paper":
        """This paper, with what it does not know taken from ``other``."""
        return replace(
            self,
            **{
                field: getattr(other, field)
                for field in ("issuer", "indexer", "issued_on", "maturity_date")
                if getattr(self, field) is None
            },
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class PaperMovement:
    """One application, redemption or interest payment.

    Attributes:
        amount: Gross money that entered or left the paper; ``None`` only in an opening
            whose cost B3 does not tell.
        unit_price: In an opening, the value of one unit on that day.
    """

    code: str
    kind: MovementKind
    movement_date: date
    quantity: Decimal
    amount: Decimal | None
    unit_price: Decimal | None = None
    source: str = "manual"
    fingerprint: str | None = None
    idempotency_key: str | None = None
    id: str | None = None
    created_at: str = ""


@dataclass(frozen=True, slots=True)
class ReportedValue:
    """Quantity and gross value of a paper according to B3.

    ``reported_on`` is the day of the file. B3 calls it "value until" the business day before,
    which is the same instant: here the value of a day has the CDI of the days before it, and
    not yet the one of the day.
    """

    code: str
    reported_on: date
    quantity: Decimal
    value: Decimal


class CdiIndex:
    """Growth of the CDI. The rate of a day pays from that day to the next business day.

    Args:
        rates: ``(day, percent of that day)``, oldest first.
    """

    def __init__(self, rates: Sequence[tuple[date, float]]):
        self._days = [day for day, _ in rates]
        self._rates = [rate / 100 for _, rate in rates]
        self._sums: dict[float, list[float]] = {}

    def covers(self, start: date) -> bool:
        return bool(self._days) and self._days[0] - start <= _CDI_GAP

    def known_until(self, day: date) -> date:
        """``day``, or the last day the stored rates reach."""
        reached = self._days[-1] + timedelta(days=1)
        while reached.weekday() > 4:
            reached += timedelta(days=1)
        return min(day, reached)

    @property
    def annual_rate(self) -> float | None:
        """Yearly rate of the last day known, as a fraction."""
        return (1 + self._rates[-1]) ** _BUSINESS_DAYS - 1 if self._rates else None

    def business_days(self, start: date, end: date) -> int:
        return max(bisect_left(self._days, end) - bisect_left(self._days, start), 0)

    def log_growth(self, start: date, end: date, share: float = 1.0) -> float:
        """Logarithm of what ``share`` of the CDI (1.0 is 100%) makes of one real."""
        if share not in self._sums:
            self._sums[share] = [
                0.0,
                *accumulate(log1p(rate * share) for rate in self._rates),
            ]
        sums = self._sums[share]
        first, last = bisect_left(self._days, start), bisect_left(self._days, end)
        return sums[max(last, first)] - sums[first]

    def growth(self, start: date, end: date) -> float:
        """What 100% of the CDI makes of one real, as a fraction."""
        return expm1(self.log_growth(start, end))


@dataclass(frozen=True, slots=True)
class _Lot:
    """Units of one application that are still held."""

    day: date
    quantity: Decimal
    unit_start: Decimal  # valor de uma unidade em ``day``
    unit_cost: Decimal | None
    is_opening: bool = False


@dataclass(frozen=True, slots=True)
class _Step:
    day: date
    lots: tuple[_Lot, ...]
    flow: Decimal
    missing: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class PaperHolding:
    """A paper still held, and what is known about its value.

    Attributes:
        invested: Cost of what is still held; ``None`` when B3 does not tell it.
        annual_rate: Gross yearly rate from now on, as a fraction; ``None`` when unknown.
        gain: Value minus cost; ``None`` when the value is only the cost.
        observed_cdi_pct: Percent of the CDI that the deduced rate is worth.
        rate_source: ``None`` when no rate is known.
        inferred_rate: Deduced rate, in the unit of ``Paper.rate``; ``None`` when told.
        reported_quantity: What B3 informed, when it differs from the movements.
        tax: Estimate for a redemption on ``value_date``; ``None`` when not calculable.
        maturity_value: Gross value expected at the end of the paper, by ``annual_rate``.
        maturity_tax: Estimate for that day; ``None`` when not calculable.
        sellable_from: Day from which every unit can be sold at the price of the day; ``None``
            when that is not known.
        is_tax_free: A gain on ``value_date`` would pay no tax.
    """

    paper: Paper
    quantity: Decimal
    invested: Decimal | None
    value: Decimal
    value_date: date
    basis: ValueBasis
    cost_reason: CostReason | None
    gain: Decimal | None
    observed_cdi_pct: float | None
    reported_quantity: Decimal | None
    is_matured: bool
    tax: RedemptionTax | None
    annual_rate: Decimal | None = None
    maturity_value: Decimal | None = None
    maturity_tax: RedemptionTax | None = None
    rate_source: RateSource | None = None
    inferred_rate: Decimal | None = None
    sellable_from: date | None = None
    is_tax_free: bool = False

    @classmethod
    def closed(cls, paper: Paper, day: date) -> "PaperHolding":
        """A paper of which nothing is left."""
        return cls(
            paper=paper,
            quantity=_ZERO,
            invested=_ZERO,
            value=_ZERO,
            value_date=day,
            basis=ValueBasis.COST,
            cost_reason=None,
            gain=None,
            observed_cdi_pct=None,
            reported_quantity=None,
            is_matured=paper.maturity_date is not None and paper.maturity_date <= day,
            tax=None,
        )


@dataclass(frozen=True, slots=True)
class MissingHistory:
    """Units redeemed whose application is not in the portfolio."""

    paper: Paper
    quantity: Decimal


class _PaperBook:
    """Everything about one paper."""

    def __init__(
        self,
        paper: Paper,
        movements: Iterable[PaperMovement],
        reports: Iterable[ReportedValue],
        cdi: CdiIndex,
    ):
        self.paper = paper
        self._movements = sorted(movements, key=_order)
        self._reports = sorted(reports, key=lambda r: r.reported_on)
        self._cdi = cdi
        self.steps = list(_walk(self._movements))
        self.rate_source: RateSource | None = None
        self.observed_share: float | None = None
        self._observed_pace: float | None = None
        self.cost_reason: CostReason | None = None
        self._paces: dict[date, float] = {}
        self._log_growth = self._choose_growth()

    def lots(self, day: date) -> tuple[_Lot, ...]:
        held: tuple[_Lot, ...] = ()
        for step in self.steps:
            if step.day > day:
                break
            held = step.lots
        return held

    def quantity(self, day: date) -> Decimal:
        return sum((lot.quantity for lot in self.lots(day)), _ZERO)

    def value(self, lot: _Lot, day: date) -> tuple[Decimal, date, ValueBasis]:
        """Value of a lot at the end of ``day``, the day it refers to, and its source."""
        start, unit, basis = lot.day, lot.unit_start, ValueBasis.COST
        following = None
        for report in self._reports:
            if lot.day <= report.reported_on <= day:
                start, unit = report.reported_on, report.value / report.quantity
                basis = ValueBasis.REPORTED
            elif report.reported_on > day and following is None:
                following = report
        if self._log_growth is None and following:
            pace = self._pace_until(following)
            grown = unit * Decimal(repr(exp(pace * (day - start).days)))
            return lot.quantity * grown, day, ValueBasis.ESTIMATED
        if not self._log_growth or not self._cdi.covers(start):
            return lot.quantity * unit, start, basis
        end = max(self._cdi.known_until(day), start)
        if basis is not ValueBasis.REPORTED or end > start:
            stop = min(end, self.paper.maturity_date or end)
            unit *= Decimal(repr(exp(self._log_growth(start, stop))))
            start, basis = end, ValueBasis.ESTIMATED
        return lot.quantity * unit, start, basis

    def worth(self, day: date) -> Decimal:
        """Value of every lot at the end of ``day``."""
        return sum((self.value(lot, day)[0] for lot in self.lots(day)), _ZERO)

    def idle(self, start: date, until: date) -> IdleMoney | None:
        """This paper, if its value stopped at the last one B3 informed, or never moved."""
        if self._log_growth is not None or not self.steps:
            return None
        last = max((r.reported_on for r in self._reports if r.reported_on <= until), default=None)
        if last and until - last <= VALUE_DELAY:
            return None
        stopped = last or date.min
        moves = [(step.day, step.flow) for step in self.steps if max(start, stopped) < step.day]
        if last and start < last:
            moves.insert(0, (last, self.worth(last)))
        days = [lot.day for lot in self.lots(until)] or [self.steps[0].day]
        reason = IdleReason.NO_INDEX
        if last and min(days) <= last:
            reason = IdleReason.OLD_VALUE
        elif self.cost_reason is CostReason.RATE_UNKNOWN:
            reason = IdleReason.NO_RATE
        return IdleMoney(
            key=self.paper.code,
            asset_class=OffExchangeClass.FIXED_INCOME,
            name=self.paper.name,
            reason=reason,
            since=max(min(days), stopped),
            value=_cents(self.worth(until)),
            start_value=_ZERO if last and start < last else _cents(self.worth(start)),
            moves=[(day, amount) for day, amount in moves if day <= until],
        )

    def _pace_until(self, report: ReportedValue) -> float:
        """Daily pace that links the last values known to the one of ``report``.

        Without it, what a paper of unknown rate earned in years would fall on the day of the
        report. Zero when there is nothing to link.
        """
        if report.reported_on not in self._paces:
            day = report.reported_on
            before = next((r for r in reversed(self._reports) if r.reported_on < day), None)
            worth, costs = report.value / report.quantity * self.quantity(day), []
            for lot in self.lots(day):
                start, unit = lot.day, lot.unit_start
                if before and before.reported_on >= lot.day:
                    start, unit = before.reported_on, before.value / before.quantity
                if start == day:  # aplicado no próprio dia: ainda não andou
                    worth -= lot.quantity * unit
                else:
                    costs.append((float(lot.quantity * unit), (day - start).days))
            has_path = costs and worth > 0 and all(cost > 0 for cost, _ in costs)
            self._paces[day] = _solve(costs, float(worth)) if has_path else 0.0
        return self._paces[report.reported_on]

    @property
    def annual_rate(self) -> Decimal | None:
        """Yearly rate from now on, as a fraction, if the CDI stays where it is."""
        indexer, cdi = self.paper.indexer, self._cdi.annual_rate
        rate = None if self.paper.rate is None else float(self.paper.rate) / 100
        if indexer is Indexer.PREFIXED:
            pace = self._observed_pace
            annual = rate if rate is not None or pace is None else exp(pace * _BUSINESS_DAYS) - 1
        elif cdi is None or indexer in (Indexer.IPCA, Indexer.OTHER):
            annual = None
        elif indexer in (Indexer.CDI_PLUS, Indexer.SELIC):
            if rate is None and indexer is Indexer.SELIC:
                rate = 0.0
            annual = None if rate is None else (1 + cdi) * (1 + rate) - 1
        else:
            share = self.observed_share if rate is None else rate
            annual = None if share is None else cdi * share
        return None if annual is None else Decimal(repr(round(annual, 6)))

    @property
    def inferred_rate(self) -> Decimal | None:
        """Deduced rate: percent of the CDI, or percent a year in a fixed rate."""
        if self._observed_pace is None:
            return None
        if self.paper.indexer is Indexer.PREFIXED:
            return Decimal(repr(round((exp(self._observed_pace * _BUSINESS_DAYS) - 1) * 100, 2)))
        return Decimal(repr(round(self.observed_share * 100, 2)))

    def _choose_growth(self) -> Callable[[date, date], float] | None:
        indexer, rate, cdi = self.paper.indexer, self.paper.rate, self._cdi
        first = self._movements[0].movement_date if self._movements else None
        if indexer in (Indexer.IPCA, Indexer.OTHER):
            self.cost_reason = CostReason.INDEX_NOT_AVAILABLE
            return None
        if first is None or not cdi.covers(first):
            self.cost_reason = CostReason.CDI_MISSING
            return None
        # O Tesouro Selic rende a Selic mais um ágio pequeno: sem ele, vale a Selic.
        if indexer is Indexer.SELIC and rate is None:
            rate = _ZERO
        if indexer and rate is not None:
            # Sem taxa informada, o Tesouro Selic usa a suposição acima, e não a diz como taxa.
            if self.paper.rate is not None:
                self.rate_source = RateSource.INFORMED
            if indexer is Indexer.CDI:
                share = float(rate) / 100
                return lambda start, end: cdi.log_growth(start, end, share)
            daily = log1p(float(rate) / 100) / _BUSINESS_DAYS
            if indexer is Indexer.PREFIXED:
                return lambda start, end: daily * cdi.business_days(start, end)
            return lambda start, end: (
                cdi.log_growth(start, end) + daily * cdi.business_days(start, end)
            )

        measure = cdi.log_growth
        if indexer is Indexer.PREFIXED:
            measure = cdi.business_days
        pace = self._pace_of_report(measure)
        if pace is not None:
            self.rate_source = RateSource.REPORT
        elif (pace := self._pace_of_redemptions(measure)) is not None:
            self.rate_source = RateSource.REDEMPTIONS
        else:
            self.cost_reason = CostReason.RATE_UNKNOWN
            return None
        return lambda start, end: pace * measure(start, end)

    def _pace_of_report(self, measure: Callable[[date, date], float]) -> float | None:
        """How fast the paper grew for each unit of ``measure`` until the value of B3.

        Only when nothing is in doubt: a bank that pays by the curve of the paper, every unit
        explained by known applications, no interest paid on the way, enough days for a cent
        not to matter, and a plausible share of the CDI.
        """
        paid_on_the_way = any(m.kind is MovementKind.INTEREST for m in self._movements)
        if self.paper.kind not in _REDEEMED_BY_ISSUER or paid_on_the_way:
            return None
        for report in reversed(self._reports):
            day, value = report.reported_on, float(report.value)
            lots = self.lots(day)
            if (
                not lots
                or any(lot.is_opening for lot in lots)
                or sum(lot.quantity for lot in lots) != report.quantity
                or self._cdi.known_until(day) < day
                or self._cdi.business_days(max(lot.day for lot in lots), day) < _MIN_REPORT_DAYS
                # Com mais de uma aplicação, não se sabe de qual saiu um resgate parcial.
                or (len(lots) > 1 and any(m.kind.is_exit for m in self._movements))
            ):
                continue
            costs = [(float(lot.quantity * lot.unit_start), lot.day) for lot in lots]
            pace = _solve([(cost, measure(start, day)) for cost, start in costs], value)
            share = _solve(
                [(cost, self._cdi.log_growth(start, day)) for cost, start in costs], value
            )
            gain = value - sum(cost for cost, _ in costs)
            low, high = _PLAUSIBLE_CDI_SHARE
            if low <= share <= high and float(_CENT) <= _MAX_REPORT_ERROR * gain:
                self.observed_share, self._observed_pace = share, pace
                return pace
        return None

    def _pace_of_redemptions(self, measure: Callable[[date, date], float]) -> float | None:
        """How fast the paper grew for each unit of ``measure``, seen in its redemptions.

        Only when the redemptions leave no doubt: one application, a bank that redeems by the
        curve of the paper, a plausible share of the CDI, and redemptions that agree.
        """
        entries = [m for m in self._movements if not m.kind.is_exit]
        if not any(lot.is_opening for step in self.steps for lot in step.lots):
            # A foto da Posição que a história já explica não é outra entrada.
            entries = [m for m in entries if m.kind is not MovementKind.OPENING]
        if (
            self.paper.kind not in _REDEEMED_BY_ISSUER
            or len(entries) != 1
            or entries[0].kind is not MovementKind.APPLICATION
        ):
            return None
        start, paid = entries[0].movement_date, _unit_amount(entries[0])
        paces, shares = [], []
        for movement in self._movements:
            if movement.kind is not MovementKind.REDEMPTION:
                continue
            price = movement.unit_price or _unit_amount(movement)
            elapsed = measure(start, movement.movement_date)
            if not elapsed or not price or not paid:
                continue
            growth = log(price / paid)
            paces.append(growth / elapsed)
            shares.append(growth / self._cdi.log_growth(start, movement.movement_date))
        low, high = _PLAUSIBLE_CDI_SHARE
        if (
            not paces
            or not all(low <= share <= high for share in shares)
            or max(paces) - min(paces) > _SHARE_TOLERANCE * max(paces)
        ):
            return None
        self.observed_share, self._observed_pace = shares[-1], paces[-1]
        return paces[-1]


class FixedIncomeBook:
    """The fixed income of one portfolio. Offers the interface of ``OffExchangeBook``.

    Args:
        cdi: ``(day, percent of that day)``, oldest first, from the first movement on.
    """

    def __init__(
        self,
        papers: Iterable[Paper],
        movements: Iterable[PaperMovement],
        reports: Iterable[ReportedValue] = (),
        cdi: Sequence[tuple[date, float]] = (),
    ):
        movements, reports, index = list(movements), list(reports), CdiIndex(cdi)
        self._papers = [
            _PaperBook(
                paper,
                (m for m in movements if m.code == paper.code),
                (r for r in reports if r.code == paper.code),
                index,
            )
            for paper in papers
        ]
        self._reports = reports

    def holdings(self, today: date) -> list[PaperHolding]:
        """Papers still held, the largest first."""
        reported_on = max((r.reported_on for r in self._reports), default=None)
        reported = {r.code: r.quantity for r in self._reports if r.reported_on == reported_on}
        found = []
        for book in self._papers:
            if lots := book.lots(today):
                holding = _describe(book, lots, today)
                if reported_on and reported_on <= today:
                    informed = reported.get(book.paper.code, _ZERO)
                    if book.quantity(reported_on) != informed:
                        holding = replace(holding, reported_quantity=informed)
                found.append(holding)
        return sorted(found, key=lambda h: (-h.value, h.paper.code))

    def positions(self, today: date) -> list[OffExchangePosition]:
        return [
            OffExchangePosition(
                key=h.paper.code,
                asset_class=OffExchangeClass.FIXED_INCOME,
                name=h.paper.name,
                # Sem o custo, não há ganho a mostrar: vale o próprio valor.
                invested=h.value if h.invested is None else h.invested,
                value=h.value,
                value_date=h.value_date,
                basis=h.basis,
                maturity=h.paper.maturity_date,
                annual_rate=h.annual_rate,
                maturity_value=h.maturity_value,
                maturity_tax=h.maturity_tax and h.maturity_tax.iof + h.maturity_tax.income_tax,
                needs_rate=h.cost_reason is CostReason.RATE_UNKNOWN,
                kind=h.paper.kind,
                label=h.paper.label,
                issuer=h.paper.issuer,
                debtor=h.paper.debtor,
                guarantee=h.paper.guarantee,
                sellable_from=h.sellable_from,
                is_tax_free=h.is_tax_free,
            )
            for h in self.holdings(today)
        ]

    def history(self, days: Sequence[date]) -> list[OffExchangeDay]:
        """Value and flow of each day.

        Money that moved before the first day asked is already in the value of that day, and
        is not a flow of it.
        """
        if not days:
            return []
        order = sorted(set(days))
        values, flows = dict.fromkeys(order, _ZERO), dict.fromkeys(order, _ZERO)
        for book in self._papers:
            for day in order:
                values[day] += book.worth(day)
            for step in book.steps:
                position = bisect_left(order, step.day)
                if step.day >= order[0] and position < len(order):
                    flows[order[position]] += step.flow
        return [OffExchangeDay(day, _cents(values[day]), _cents(flows[day])) for day in days]

    def flows(self) -> list[tuple[date, Decimal]]:
        """Every movement, whatever the paper."""
        return [(step.day, step.flow) for book in self._papers for step in book.steps]

    def unit_prices(self, _start: date) -> dict[str, list[tuple[date, float]]]:
        return {}

    def idle(self, start: date, until: date) -> list[IdleMoney]:
        found = (book.idle(start, until) for book in self._papers)
        return [money for money in found if money]

    def missing_history(self) -> list[MissingHistory]:
        """Papers redeemed beyond what the portfolio knows was applied."""
        return [
            MissingHistory(book.paper, book.steps[-1].missing)
            for book in self._papers
            if book.steps and book.steps[-1].missing
        ]


def held_quantity(movements: Iterable[PaperMovement]) -> Decimal:
    """Units of one paper left after every movement."""
    steps = list(_walk(sorted(movements, key=_order)))
    return sum((lot.quantity for lot in steps[-1].lots), _ZERO) if steps else _ZERO


def missing_quantity(movements: Iterable[PaperMovement]) -> Decimal:
    """Units of one paper redeemed without a known application."""
    steps = list(_walk(sorted(movements, key=_order)))
    return steps[-1].missing if steps else _ZERO


def _order(movement: PaperMovement) -> tuple:
    return movement.movement_date, _SAME_DAY[movement.kind], movement.created_at


def _walk(movements: Iterable[PaperMovement]) -> Iterable[_Step]:
    """State after each movement. The oldest application is redeemed first."""
    lots: list[_Lot] = []
    missing = _ZERO
    for movement in movements:
        day, quantity, amount = movement.movement_date, movement.quantity, movement.amount
        held = sum((lot.quantity for lot in lots), _ZERO)
        flow = _ZERO
        if movement.kind is MovementKind.APPLICATION:
            unit = amount / quantity
            lots.append(_Lot(day, quantity, unit, unit))
            flow = amount
        elif movement.kind is MovementKind.OPENING:
            missing = _ZERO
            # Quando a história já explica a quantidade, ela diz mais que a foto.
            if held != quantity:
                unit = movement.unit_price or _unit_amount(movement) or _ZERO
                flow = unit * quantity - sum(lot.unit_start * lot.quantity for lot in lots)
                lots = [_Lot(day, quantity, unit, _unit_amount(movement), is_opening=True)]
        elif movement.kind is MovementKind.INTEREST:
            flow = -amount if held else _ZERO
        else:
            explained = min(quantity, held)
            missing += quantity - explained
            flow = -amount * explained / quantity
            lots = _redeem(lots, explained)
        yield _Step(day, tuple(lots), flow, missing)


def _redeem(lots: list[_Lot], quantity: Decimal) -> list[_Lot]:
    left = []
    for lot in lots:
        taken = min(lot.quantity, quantity)
        quantity -= taken
        if lot.quantity > taken:
            left.append(replace(lot, quantity=lot.quantity - taken))
    return left


def _describe(book: _PaperBook, lots: tuple[_Lot, ...], today: date) -> PaperHolding:
    valued = [(lot, *book.value(lot, today)) for lot in lots]
    order = list(ValueBasis)
    basis = max((basis for *_, basis in valued), key=order.index)
    value = _cents(sum((value for _, value, *_ in valued), _ZERO))
    invested = None
    if all(lot.unit_cost is not None for lot in lots):
        invested = _cents(sum((lot.quantity * lot.unit_cost for lot in lots), _ZERO))
    gain = None if invested is None or basis is ValueBasis.COST else value - invested

    maturity, annual_rate = book.paper.maturity_date, book.annual_rate
    at_end = None
    if maturity and annual_rate is not None and basis is not ValueBasis.COST:
        at_end = [
            (lot, _grown(worth, annual_rate, sessions_between(day, maturity)), maturity)
            for lot, worth, day, _ in valued
        ]
    return PaperHolding(
        paper=book.paper,
        quantity=sum((lot.quantity for lot in lots), _ZERO),
        invested=invested,
        value=value,
        value_date=min(day for _, _, day, _ in valued),
        basis=basis,
        cost_reason=book.cost_reason if basis is ValueBasis.COST else None,
        gain=gain,
        observed_cdi_pct=round(book.observed_share * 100, 1) if book.observed_share else None,
        reported_quantity=None,
        is_matured=maturity is not None and maturity <= today,
        tax=None
        if gain is None
        else _tax(book.paper, [(lot, worth, day) for lot, worth, day, _ in valued]),
        annual_rate=annual_rate,
        maturity_value=at_end and _cents(sum((worth for _, worth, _ in at_end), _ZERO)),
        maturity_tax=at_end and _tax(book.paper, at_end),
        rate_source=book.rate_source,
        inferred_rate=book.inferred_rate,
        sellable_from=_sellable_from(book.paper, lots),
        is_tax_free=_is_tax_free(book.paper, lots, today),
    )


def _sellable_from(paper: Paper, lots: Iterable[_Lot]) -> date | None:
    """The Treasury buys its bonds back on every business day. Others depend on the bank, and
    the files of B3 do not tell."""
    if paper.kind is not PaperKind.TREASURY:
        return None
    last = max(lot.day for lot in lots)
    return last + _LOCKED_FOR if _LOCKED_TREASURY.search(paper.code) else last


def _is_tax_free(paper: Paper, lots: Iterable[_Lot], today: date) -> bool:
    taxes = [
        estimate_tax(
            paper.kind,
            applied_on=None if lot.is_opening else lot.day,
            redeemed_on=today,
            gain=Decimal(100),
            issued_on=paper.issued_on,
        )
        for lot in lots
    ]
    return all(tax is not None and not tax.iof + tax.income_tax for tax in taxes)


def _grown(value: Decimal, annual_rate: Decimal, sessions: int) -> Decimal:
    return value * Decimal(repr((1 + float(annual_rate)) ** (sessions / _BUSINESS_DAYS)))


def _tax(paper: Paper, valued: Iterable[tuple[_Lot, Decimal, date]]) -> RedemptionTax | None:
    """Tax if each lot were redeemed by that value, on that day."""
    taxes = []
    for lot, worth, day in valued:
        if lot.unit_cost is None:
            return None
        tax = estimate_tax(
            paper.kind,
            applied_on=None if lot.is_opening else lot.day,
            redeemed_on=day,
            gain=worth - lot.quantity * lot.unit_cost,
            issued_on=paper.issued_on,
        )
        if tax is None:
            return None
        taxes.append(tax)
    return RedemptionTax.total(taxes)


def _solve(costs: list[tuple[float, float]], value: float) -> float:
    """Pace at which each cost, growing for its own time, adds up to ``value``."""
    if len(costs) == 1:
        ((cost, elapsed),) = costs
        return log(value / cost) / elapsed
    # A soma cresce junto com o ritmo: Newton a partir de zero chega em poucos passos.
    pace = 0.0
    for _ in range(50):
        grown = [(cost * exp(pace * elapsed), elapsed) for cost, elapsed in costs]
        step = (value - sum(worth for worth, _ in grown)) / sum(w * t for w, t in grown)
        pace += step
        if abs(step) < 1e-12:
            break
    return pace


def _unit_amount(movement: PaperMovement) -> Decimal | None:
    if movement.amount is None or not movement.quantity:
        return None
    return movement.amount / movement.quantity


def _cents(value: Decimal) -> Decimal:
    return value.quantize(_CENT)
