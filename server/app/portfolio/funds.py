"""Investment funds of a portfolio: records, position, estimated tax and daily value."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from enum import StrEnum

from app.portfolio.off_exchange import (
    VALUE_DELAY,
    IdleMoney,
    IdleReason,
    OffExchangeClass,
    OffExchangeDay,
    OffExchangePosition,
    ValueBasis,
)

_ZERO = Decimal(0)
_CENT = Decimal("0.01")
# A cota do extrato tem 8 casas; a da CVM, 12.
_SAME_QUOTA = Decimal("0.00000001")
# O pedido vira cotas alguns dias depois, e o saldo usa a cota de dias antes.
_QUOTA_WINDOW = timedelta(days=10)
_DUST = Decimal("0.00001")


class FundMovementKind(StrEnum):
    APPLICATION = "application"
    REDEMPTION = "redemption"
    COME_COTAS = "come_cotas"  # imposto semestral, cobrado em cotas


class FundTaxRule(StrEnum):
    """How the gain is taxed. ``UNKNOWN`` when CVM does not tell the term of the fund."""

    STOCKS = "stocks"
    LONG_TERM = "long_term"
    SHORT_TERM = "short_term"
    EXEMPT = "exempt"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True, kw_only=True)
class FundMovement:
    """One line of the statement, or one entry typed by the person.

    Attributes:
        fund_name: As written in the statement; it identifies the fund until ``cnpj`` is known.
        day: Day of the request. The units may be priced some days later.
        units: ``None`` in a typed entry: calculated from the quota of the day.
        gross: Money applied or redeemed, before tax. In ``COME_COTAS``, the tax.
        superseded: A typed entry that a statement line already describes.
    """

    fund_name: str
    kind: FundMovementKind
    day: date
    gross: Decimal
    cnpj: str | None = None
    units: Decimal | None = None
    quota: Decimal | None = None
    iof: Decimal = _ZERO
    income_tax: Decimal = _ZERO
    is_manual: bool = False
    superseded: bool = False
    fingerprint: str | None = None
    id: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class FundBalance:
    """What the bank informed on ``day``. The quota is usually of the session before."""

    fund_name: str
    day: date
    units: Decimal
    quota: Decimal
    gross: Decimal
    iof: Decimal
    income_tax: Decimal
    net: Decimal
    period_start: date | None = None
    cnpj: str | None = None


@dataclass(frozen=True, slots=True)
class FundProfile:
    """The fund in the registry of CVM."""

    cnpj: str
    name: str
    tax_rule: FundTaxRule


@dataclass(frozen=True, slots=True)
class QuotaSeries:
    """Published quotas of one fund, or of one subclass of it, oldest first."""

    days: list[date]
    quotas: list[Decimal]

    def at(self, day: date) -> tuple[date, Decimal] | None:
        """Last quota published until ``day``."""
        position = bisect_right(self.days, day)
        return (self.days[position - 1], self.quotas[position - 1]) if position else None

    def day_of(self, quota: Decimal, near: date) -> date | None:
        """Day whose quota is ``quota``, the closest to ``near``."""
        return min(
            (
                day
                for day, value in self._between(near - _QUOTA_WINDOW, near + _QUOTA_WINDOW)
                if abs(value - quota) <= _SAME_QUOTA
            ),
            key=lambda day: abs(day - near),
            default=None,
        )

    def covers(self, near: date) -> bool:
        """Whether quotas around ``near`` were published, before and after it."""
        return bool(self._between(near, near + _QUOTA_WINDOW)) and self.at(near) is not None

    def _between(self, start: date, end: date) -> list[tuple[date, Decimal]]:
        first, last = bisect_left(self.days, start), bisect_right(self.days, end)
        return list(zip(self.days[first:last], self.quotas[first:last]))


@dataclass(slots=True)
class _Lot:
    """Units of one application still held.

    ``cost`` is ``None`` when the statement does not go back to the purchase. ``tax_paid`` is
    what the half-yearly tax already took from it.
    """

    day: date
    units: Decimal
    cost: Decimal | None
    taxed_quota: Decimal
    tax_paid: Decimal = _ZERO


@dataclass(frozen=True, slots=True, kw_only=True)
class FundPosition:
    """One fund still held.

    ``invested`` is ``None`` when part of the purchases is unknown, and ``income_tax``,
    ``iof`` and ``net`` when the tax cannot be estimated.
    """

    key: str
    fund_name: str
    profile: FundProfile | None
    units: Decimal | None
    quota: Decimal | None
    value_date: date
    invested: Decimal | None
    gross: Decimal
    iof: Decimal | None
    income_tax: Decimal | None
    net: Decimal | None
    basis: ValueBasis
    quota_source: str | None  # "cvm" ou "statement"
    tax_source: str | None  # "statement", "estimated" ou None
    has_missing_history: bool


@dataclass(frozen=True, slots=True)
class _Change:
    """What one movement does to the units, on the day the quota was priced."""

    day: date
    movement: FundMovement
    units: Decimal
    quota: Decimal

    @property
    def effective_day(self) -> date:
        """An application counts from the request; a redemption, when it is priced."""
        return self.movement.day if self.units > 0 else self.day


@dataclass(slots=True)
class _Fund:
    key: str
    name: str
    profile: FundProfile | None
    movements: list[FundMovement]
    balance: FundBalance | None
    cvm: QuotaSeries | None
    quotas: QuotaSeries  # a da CVM ou, sem ela, as que vieram no extrato
    changes: list[_Change] = field(default_factory=list)
    unpriced: list[FundMovement] = field(default_factory=list)
    opening_units: Decimal = _ZERO
    opening_day: date | None = None
    has_gap: bool = False

    def quota_on(self, day: date) -> Decimal:
        """Quota of ``day`` or, before the first one known, that first one."""
        point = self.quotas.at(day)
        return point[1] if point else self.quotas.quotas[0]


class FundsBook:
    """The funds of one portfolio. Implements ``OffExchangeBook``.

    Lines of the same fund are joined by CNPJ and, while it is unknown, by name.
    """

    def __init__(
        self,
        movements: Iterable[FundMovement],
        balances: Iterable[FundBalance],
        quotes: Mapping[str, Sequence[QuotaSeries]],
        profiles: Mapping[str, FundProfile],
    ):
        """
        Args:
            balances: Every balance informed; only the latest of each fund is used.
            quotes: By CNPJ, one series for each subclass.
        """
        by_fund: dict[str, tuple[list[FundMovement], list[FundBalance]]] = defaultdict(
            lambda: ([], [])
        )
        movements, balances = list(movements), list(balances)
        # O CNPJ respondido em uma linha vale para todas as que têm o mesmo nome.
        cnpjs = {row.fund_name: row.cnpj for row in [*movements, *balances] if row.cnpj}
        for row in movements:
            if not row.superseded:
                by_fund[cnpjs.get(row.fund_name) or row.fund_name][0].append(row)
        for row in balances:
            by_fund[cnpjs.get(row.fund_name) or row.fund_name][1].append(row)
        self._funds = [
            _build(key, rows, informed, quotes.get(key, ()), profiles.get(key))
            for key, (rows, informed) in sorted(by_fund.items())
        ]

    def positions(self, today: date) -> list[OffExchangePosition]:
        return [
            OffExchangePosition(
                key=position.key,
                asset_class=OffExchangeClass.FUND,
                name=position.profile.name if position.profile else position.fund_name,
                # Custo desconhecido não vira ganho: na soma, vale o próprio valor.
                invested=position.gross if position.invested is None else position.invested,
                value=position.gross,
                value_date=position.value_date,
                basis=position.basis,
            )
            for position in self.details(today)
        ]

    def details(self, today: date) -> list[FundPosition]:
        """Funds still held, with quota and tax."""
        found = [_position(fund, today) for fund in self._funds]
        return [position for position in found if position]

    def flows(self) -> list[tuple[date, Decimal]]:
        """Every application and redemption, whatever the fund."""
        return [event for fund in self._funds for event in _flows(fund)]

    def movements_of(self, key: str) -> list[FundMovement]:
        """Movements of one fund, newest first."""
        rows = [row for fund in self._funds if fund.key == key for row in fund.movements]
        return sorted(rows, key=lambda row: row.day, reverse=True)

    def history(self, days: Sequence[date]) -> list[OffExchangeDay]:
        """Value and flow of each day.

        Between the request and the day the units are priced, the money counts at cost.
        """
        if not days:
            return []
        order = sorted(set(days))
        values = dict.fromkeys(order, _ZERO)
        flows = dict.fromkeys(order, _ZERO)
        for fund in self._funds:
            events = _flows(fund)
            for day in order:
                values[day] += _value_on(fund, day)
            for day, amount in events:
                # Dinheiro que entrou antes do primeiro dia pedido já está no valor dele.
                if order[0] <= day <= order[-1]:
                    flows[order[bisect_left(order, day)]] += amount
        return [OffExchangeDay(day, _cents(values[day]), flows[day]) for day in days]

    def unit_prices(self, start: date) -> dict[str, list[tuple[date, float]]]:
        return {
            fund.key: [
                (day, float(quota))
                for day, quota in zip(fund.quotas.days, fund.quotas.quotas)
                if day >= start
            ]
            for fund in self._funds
        }

    def idle(self, start: date, until: date) -> list[IdleMoney]:
        """Funds without a quota for longer than the usual delay.

        A gap already closed is not here: the next quota brought all that was earned in it.
        """
        found = (_idle(fund, start, until) for fund in self._funds)
        return [money for money in found if money]


def pick_series(
    series: Sequence[QuotaSeries], printed: Sequence[tuple[date, Decimal]]
) -> QuotaSeries | None:
    """The series the person holds, confirmed by the quotas printed in the statement.

    Subclasses of a fund have different quotas and the statement does not name them. The same
    test catches a wrong CNPJ: a series that covers those days and never matches is refused.
    """
    checkable = []
    for candidate in series:
        near = [(day, quota) for day, quota in printed if candidate.covers(day)]
        if any(candidate.day_of(quota, day) for day, quota in near):
            return candidate
        checkable.append(bool(near))
    if len(series) == 1 and not checkable[0]:
        return series[0]
    return None


def _build(
    key: str,
    movements: list[FundMovement],
    balances: list[FundBalance],
    series: Sequence[QuotaSeries],
    profile: FundProfile | None,
) -> _Fund:
    balance = max(balances, key=lambda row: row.day, default=None)
    printed = [(row.day, row.quota) for row in [*movements, *balances] if row.quota]
    cvm = pick_series(series, printed)
    points = sorted(dict(printed).items())
    own = QuotaSeries([day for day, _ in points], [quota for _, quota in points])
    fund = _Fund(
        key=key,
        name=balance.fund_name if balance else movements[-1].fund_name,
        profile=profile,
        movements=movements,
        balance=balance,
        cvm=cvm,
        quotas=cvm or own,
    )
    for row in movements:
        priced = _price(row, cvm)
        if priced:
            fund.changes.append(priced)
        else:
            fund.unpriced.append(row)
    if balance:
        # Mais cotas que as compras conhecidas: o extrato começa depois das primeiras.
        # Pedido ainda sem cota no dia do saldo não está nas cotas informadas.
        known = sum(
            (change.units for change in fund.changes if _is_in_balance(change, balance)), _ZERO
        )
        missing = balance.units - known
        starts = [row.period_start for row in balances if row.period_start]
        first = min([row.day for row in movements] + starts + [balance.day])
        if missing > _DUST:
            fund.opening_units, fund.opening_day = missing, first
            fund.has_gap = True
        elif missing < -_DUST:
            # Saiu dinheiro que não está nas linhas lidas: vale a quantidade do banco.
            exit_row = FundMovement(
                fund_name=balance.fund_name,
                kind=FundMovementKind.REDEMPTION,
                day=balance.day,
                gross=_cents(-missing * balance.quota),
            )
            fund.changes.append(_Change(balance.day, exit_row, missing, balance.quota))
            fund.has_gap = True
    # No mesmo dia, a aplicação vem antes do que tira cotas.
    fund.changes.sort(key=lambda change: (change.effective_day, change.units < 0))
    return fund


def _is_in_balance(change: _Change, balance: FundBalance) -> bool:
    if change.movement.is_manual:
        return change.day <= balance.day
    # Linha do extrato já entra com cotas, mesmo quando a cota é do dia seguinte.
    return change.movement.day <= balance.day


def _price(row: FundMovement, cvm: QuotaSeries | None) -> _Change | None:
    """Units of a movement and the day they were priced; ``None`` without a quota."""
    units, quota, day = row.units, row.quota, row.day
    if quota:
        day = (cvm and cvm.day_of(quota, row.day)) or row.day
    elif cvm and cvm.covers(row.day):
        first = bisect_left(cvm.days, row.day)
        day, quota = cvm.days[first], cvm.quotas[first]
    if not quota:
        return None
    units = row.gross / quota if units is None else units
    sign = 1 if row.kind is FundMovementKind.APPLICATION else -1
    return _Change(max(day, row.day), row, sign * units, quota)


def _lots(fund: _Fund, until: date) -> list[_Lot]:
    """Applications still held on ``until``, oldest first (first in, first out)."""
    lots: list[_Lot] = []
    if fund.opening_units and fund.opening_day <= until:
        quota = fund.quota_on(fund.opening_day)
        lots.append(_Lot(fund.opening_day, fund.opening_units, None, quota))
    for change in fund.changes:
        if change.effective_day > until:
            break
        if change.movement.kind is FundMovementKind.APPLICATION:
            lots.append(
                _Lot(change.movement.day, change.units, change.movement.gross, change.quota)
            )
        elif change.movement.kind is FundMovementKind.REDEMPTION:
            _redeem(lots, -change.units)
        else:
            _pay_come_cotas(lots, -change.units, change.quota)
    return [lot for lot in lots if lot.units > _DUST]


def _redeem(lots: list[_Lot], units: Decimal) -> None:
    for lot in lots:
        taken = min(lot.units, units)
        if taken <= 0:
            continue
        left = (lot.units - taken) / lot.units
        lot.units -= taken
        lot.cost = None if lot.cost is None else lot.cost * left
        lot.tax_paid *= left
        units -= taken


def _pay_come_cotas(lots: list[_Lot], units: Decimal, quota: Decimal) -> None:
    """Share the units taken as tax among the lots, by the gain each one had."""
    gains = [max(lot.units * (quota - lot.taxed_quota), _ZERO) for lot in lots]
    shares = gains if sum(gains) else [lot.units for lot in lots]
    total = sum(shares)
    for lot, share in zip(lots, shares):
        taken = min(units * share / total, lot.units) if total else _ZERO
        lot.units -= taken
        lot.tax_paid += taken * quota
        lot.taxed_quota = max(lot.taxed_quota, quota)


def _position(fund: _Fund, today: date) -> FundPosition | None:
    lots = _lots(fund, today)
    pending = [row for row in fund.unpriced if row.day <= today]
    waiting = sum((_signed_gross(row) for row in pending), _ZERO)
    units = sum((lot.units for lot in lots), _ZERO)
    balance = fund.balance if fund.balance and fund.balance.day <= today else None
    changed_since = balance and any(not _is_in_balance(change, balance) for change in fund.changes)
    if balance and not changed_since:
        units = balance.units
    point = fund.quotas.at(today)
    if units <= _DUST and waiting <= 0:
        return None

    from_cvm = fund.cvm is not None and point is not None
    # O extrato vale enquanto for mais novo que a última cota publicada.
    use_balance = bool(
        balance and not changed_since and not waiting and (not from_cvm or balance.day > point[0])
    )
    is_cost_known = not fund.has_gap
    invested = sum((lot.cost for lot in lots), _ZERO) + waiting if is_cost_known else None
    rule = fund.profile.tax_rule if fund.profile else FundTaxRule.UNKNOWN
    if use_balance:
        gross, quota, value_date = balance.gross, balance.quota, balance.day
        taxes, tax_source = (balance.iof, balance.income_tax), "statement"
        basis = ValueBasis.REPORTED
    else:
        quota = point[1] if point and units > _DUST else None
        value_date = point[0] if quota else max(row.day for row in pending)
        gross = _cents(units * quota if quota else _ZERO) + waiting
        taxes = _estimate_tax(lots, rule, quota, today) if quota else (_ZERO, _ZERO)
        tax_source = "estimated" if taxes else None
        only_reported = all(change.movement.units is not None for change in fund.changes)
        basis = (
            ValueBasis.COST
            if not quota
            else ValueBasis.REPORTED
            if from_cvm and only_reported and not waiting
            else ValueBasis.ESTIMATED
        )
    iof, income_tax = taxes or (None, None)
    return FundPosition(
        key=fund.key,
        fund_name=fund.name,
        profile=fund.profile,
        units=units if quota else None,
        quota=quota,
        value_date=value_date,
        invested=None if invested is None else _cents(invested),
        gross=gross,
        iof=iof,
        income_tax=income_tax,
        net=gross - iof - income_tax if taxes else None,
        basis=basis,
        quota_source=None if not quota else "statement" if use_balance or not from_cvm else "cvm",
        tax_source=tax_source,
        has_missing_history=not is_cost_known,
    )


def _estimate_tax(
    lots: list[_Lot], rule: FundTaxRule, quota: Decimal, today: date
) -> tuple[Decimal, Decimal] | None:
    """IOF and income tax if everything were redeemed today; ``None`` when unknown.

    Each application is taxed by itself: the loss of one does not reduce the tax of another.
    """
    if rule is FundTaxRule.EXEMPT:
        return _ZERO, _ZERO
    iof_total = tax_total = _ZERO
    for lot in lots:
        if lot.cost is None:
            return None
        held = (today - lot.day).days
        gain = lot.units * quota + lot.tax_paid - lot.cost
        if gain <= 0:
            continue
        rate = tax_rate(rule, held)
        if rate is None:
            return None
        iof = _ZERO if rule is FundTaxRule.STOCKS else _truncate(gain * iof_rate(held))
        due = _truncate((gain - iof) * rate - lot.tax_paid)
        iof_total += iof
        tax_total += max(due, _ZERO)
    return iof_total, tax_total


def tax_rate(rule: FundTaxRule, held_days: int) -> Decimal | None:
    """Income tax rate on the gain of an application redeemed after ``held_days``."""
    if rule is FundTaxRule.EXEMPT:
        return _ZERO
    if rule is FundTaxRule.STOCKS:
        return Decimal("0.15")
    if held_days <= 180:
        return Decimal("0.225")
    if held_days <= 360 or rule is FundTaxRule.SHORT_TERM:
        return Decimal("0.20")
    if rule is FundTaxRule.UNKNOWN:  # daqui em diante depende do prazo do fundo
        return None
    return Decimal("0.175") if held_days <= 720 else Decimal("0.15")


def iof_rate(held_days: int) -> Decimal:
    """Part of the gain taken by IOF in the first 30 days: 96% on day 1, zero on day 30."""
    return Decimal(max(30 - max(held_days, 1), 0) * 100 // 30) / 100


def _value_on(fund: _Fund, day: date) -> Decimal:
    units = value = _ZERO
    if fund.opening_day and fund.opening_day <= day:
        units += fund.opening_units
    for change in fund.changes:
        if change.day <= day:
            units += change.units
        elif change.effective_day <= day:
            value += change.movement.gross
    value += sum((_signed_gross(row) for row in fund.unpriced if row.day <= day), _ZERO)
    if units <= _DUST:
        return max(value, _ZERO)
    return value + units * fund.quota_on(day)


def _flows(fund: _Fund) -> list[tuple[date, Decimal]]:
    """Money of the person that entered or left. The half-yearly tax is not a withdrawal."""
    events = [
        (change.effective_day, _signed_gross(change.movement))
        for change in fund.changes
        if change.movement.kind is not FundMovementKind.COME_COTAS
    ]
    events += [(row.day, _signed_gross(row)) for row in fund.unpriced]
    if fund.opening_day:
        value = fund.opening_units * fund.quota_on(fund.opening_day)
        events.append((fund.opening_day, _cents(value)))
    return events


def _idle(fund: _Fund, start: date, until: date) -> IdleMoney | None:
    value = _value_on(fund, until)
    events = sorted(event for event in _flows(fund) if event[0] <= until)
    if not value or not events:
        return None
    point = fund.quotas.at(until)
    last = point[0] if point else None
    if until - (last or events[0][0]) <= VALUE_DELAY:
        return None
    stopped = last or date.min
    moves = [event for event in events if max(start, stopped) < event[0]]
    if last and start < last:
        moves.insert(0, (last, _value_on(fund, last)))
    return IdleMoney(
        key=fund.key,
        asset_class=OffExchangeClass.FUND,
        name=fund.profile.name if fund.profile else fund.name,
        reason=IdleReason.OLD_VALUE if last else IdleReason.NO_QUOTA,
        since=last or events[0][0],
        value=_cents(value),
        start_value=_ZERO if last and start < last else _cents(_value_on(fund, start)),
        moves=moves,
    )


def _signed_gross(row: FundMovement) -> Decimal:
    if row.kind is FundMovementKind.APPLICATION:
        return row.gross
    return -row.gross


def _cents(value: Decimal) -> Decimal:
    return value.quantize(_CENT, ROUND_HALF_UP)


def _truncate(value: Decimal) -> Decimal:
    return value.quantize(_CENT, ROUND_DOWN)
