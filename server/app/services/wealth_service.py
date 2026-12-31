"""Everything a person has in one place: by class, month by month and what may come next."""

import math
from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from postgrest.exceptions import APIError

from app.market_data.calendar import closed_sessions, session_after
from app.market_data.models import Benchmark
from app.portfolio.fixed_income import CdiIndex
from app.portfolio.ledger import walk
from app.portfolio.models import TransactionKind
from app.portfolio.off_exchange import (
    OffExchangeBook,
    OffExchangeClass,
    OffExchangeDay,
    OffExchangePosition,
    ValueBasis,
)
from app.portfolio.performance import Balance
from app.portfolio.projection import Range, combine, grown
from app.portfolio.wealth import (
    Flow,
    Month,
    month_ends,
    monthly,
    same_money,
    to_cents,
)
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.repositories.errors import is_missing_table
from app.schemas import wealth as out
from app.schemas.asset_forecast import AssetForecastOut
from app.services.asset_forecasts import EXPECTED_RATE, AssetForecasts
from app.services.portfolio_service import PortfolioError, PortfolioReading, PortfolioService

# Quem lê a renda fixa e os fundos de uma carteira, pelo id dela.
OffExchangeBooks = Mapping[OffExchangeClass, Callable[[str], OffExchangeBook]]

_BRASILIA = timezone(timedelta(hours=-3))
_HORIZONS = {1: 21, 3: 63}
# Previsão mais velha que isto é de ativo que deixou de ter preço.
_FORECAST_AGE = timedelta(days=10)
# Folga para o CDI, que só sai no dia útil seguinte, ter um valor em 1º de janeiro.
_CDI_LOOKBACK = timedelta(days=15)
_CDI_AGE = timedelta(days=10)
_YEAR = timedelta(days=365)
_INFORMED = {TransactionKind.INITIAL_POSITION, TransactionKind.ADJUSTMENT}


@dataclass(frozen=True, slots=True)
class _Item:
    """One thing with a value, whatever its class. ``invested`` is ``None`` when unknown."""

    key: str
    name: str
    asset_class: out.WealthClass
    value: float
    invested: float | None
    value_date: date
    is_estimated: bool = False
    asset_id: int | None = None
    paper: OffExchangePosition | None = None


class WealthService:
    """Reads the exchange part from ``PortfolioService`` and the rest from ``books``."""

    def __init__(
        self,
        portfolios: PortfolioService,
        forecasts: AssetForecasts,
        benchmarks: BenchmarksRepository,
        books: OffExchangeBooks,
        now: datetime | None = None,
    ):
        self._portfolios = portfolios
        self._forecasts = forecasts
        self._benchmarks = benchmarks
        self._books = books
        now = now or datetime.now(timezone.utc)
        self._today = now.astimezone(_BRASILIA).date()
        self._last_session = closed_sessions(now)[-1]

    def wealth(self, portfolio_id: str, months: int) -> out.WealthOut:
        """Raises ``PortfolioError`` for a simulated portfolio: it is not wealth."""
        # A conta do ano precisa de todos os meses dele, mesmo quando a tela pede menos.
        days = month_ends(self._today, max(months, self._today.month))
        reading = self._portfolios.reading(portfolio_id, days[0])
        if reading.is_simulated:
            raise PortfolioError("O patrimônio só existe na carteira real.")
        exchange = reading.history.balances(days)
        balances: list = [exchange]
        flows: list[Flow] = reading.history.flows()
        papers: list[OffExchangePosition] = []
        unavailable = []
        for off_class in OffExchangeClass:
            answer = self._read_book(off_class, portfolio_id, days)
            if answer is None:
                unavailable.append(off_class)
                continue
            papers += answer[0]
            balances.append(answer[1])
            flows += [(day, float(amount)) for day, amount in answer[2]]

        items = [*_exchange_items(reading), *map(_paper_item, papers)]
        total = sum(item.value for item in items)
        known = [item for item in items if item.invested is not None]
        invested = sum(item.invested for item in known)
        result = sum(item.value for item in known) - invested if known else None
        rows = self._months(reading, exchange, monthly(days, balances, flows, total))
        cdi = self._cdi() if flows or items else CdiIndex([])
        return out.WealthOut(
            portfolio_id=portfolio_id,
            name=reading.name,
            total=_money(total),
            invested=_money(invested),
            result=_money(result),
            result_pct=_ratio(result, invested),
            value_date=max((item.value_date for item in items), default=None),
            oldest_value_date=min((item.value_date for item in items), default=None),
            classes=_classes(items, total),
            unavailable_classes=unavailable,
            incomplete=_incomplete(reading, items),
            started_on=min((day for day, _ in flows), default=None),
            months=_with_missing(days[-months:], rows),
            history_left_out=_without_history(reading, days[-months - 1]),
            day=_last_session(reading, total),
            year=self._year(reading, rows, flows, cdi),
            upcoming=self._upcoming(reading, papers),
            projections=self._projections(reading, items, total, cdi.annual_rate),
        )

    def _read_book(
        self, off_class: OffExchangeClass, portfolio_id: str, days: list[date]
    ) -> tuple[list[OffExchangePosition], list[OffExchangeDay], list] | None:
        """``None`` while there is no reader of the class, or no table for it."""
        if off_class not in self._books:
            return None
        try:
            book = self._books[off_class](portfolio_id)
            return book.positions(self._today), book.history(days), book.flows()
        except APIError as error:
            if not is_missing_table(error):
                raise
            return None

    def _months(
        self, reading: PortfolioReading, exchange: list[Balance], months: list[Month]
    ) -> list[out.WealthMonthOut]:
        income: dict[str, float] = defaultdict(float)
        for entry in reading.income:
            if entry.status == "paid" and entry.payment_date:
                income[f"{entry.payment_date:%Y-%m}"] += float(entry.known_amount)
        # Pelo livro, que pula a Posição da B3 quando os lançamentos já a explicam.
        informed = {
            f"{step.transaction.trade_date:%Y-%m}"
            for step in walk(reading.transactions)
            if step.transaction.kind in _INFORMED and step.transaction.asset_id in reading.bars
        }
        estimated = {f"{day.day:%Y-%m}" for day in exchange if day.is_estimated}
        return [
            out.WealthMonthOut(
                month=month.month,
                until=month.until,
                is_partial=month.until == self._today,
                previous_value=month.previous_value,
                value=month.value,
                contributions=month.contributions,
                result=month.result,
                income=_money(income[month.month]),
                earned=_money(month.result + _money(income[month.month])),
                contributions_total=month.contributions_total,
                has_informed_positions=month.month in informed,
                is_estimated=month.month in estimated,
            )
            for month in months
        ]

    def _cdi(self) -> CdiIndex:
        """CDI of this year, with a little before it."""
        start = self._today.replace(month=1, day=1) - _CDI_LOOKBACK
        rows = self._benchmarks.history(Benchmark.CDI, start)
        return CdiIndex([(date.fromisoformat(row["date"]), float(row["value"])) for row in rows])

    # Conta do ano

    def _year(
        self,
        reading: PortfolioReading,
        months: list[out.WealthMonthOut],
        flows: list[Flow],
        cdi: CdiIndex,
    ) -> out.WealthYearOut | None:
        """The months of this year added up: the bars and the account tell the same story."""
        year = [month for month in months if month.month[:4] == str(self._today.year)]
        if not year:
            return None
        before = self._today.replace(month=1, day=1) - timedelta(days=1)
        paid = [
            entry
            for entry in reading.income
            if entry.status == "paid" and entry.payment_date and entry.payment_date > before
        ]
        start_value = year[0].previous_value
        earned = _money(sum(month.earned for month in year))
        moves = flows + [(entry.payment_date, -float(entry.known_amount)) for entry in paid]
        return out.WealthYearOut(
            year=self._today.year,
            start_date=max(before, min(day for day, _ in flows)),
            first_month=year[0].month,
            previous_value=start_value,
            contributions=_money(sum(month.contributions for month in year)),
            earned=earned,
            income=_money(sum(month.income for month in year)),
            value=year[-1].value,
            income_has_gross=any(entry.net_amount is None for entry in paid),
            has_informed_positions=any(month.has_informed_positions for month in year),
            is_estimated=any(month.is_estimated for month in year),
            cdi=self._against_cdi(before, start_value, earned, moves, cdi),
        )

    def _against_cdi(
        self, start: date, start_value: float, earned: float, moves: list[Flow], cdi: CdiIndex
    ) -> out.CdiComparisonOut | None:
        # Sem valor no começo do ano, conta do primeiro dia com dinheiro.
        days = [start] if start_value else [day for day, _ in moves if day > start]
        if not days or not cdi.covers(min(days)):
            return None
        until = cdi.known_until(self._today)
        if self._today - until > _CDI_AGE:
            return None
        would = _money(same_money(start_value, moves, cdi.growth, [start, self._today])[-1])
        return out.CdiComparisonOut(earned=would, difference=_money(earned - would), until=until)

    # O que vai cair na conta

    def _upcoming(
        self, reading: PortfolioReading, papers: list[OffExchangePosition]
    ) -> list[out.UpcomingOut]:
        latest = self._today + _YEAR
        rows = []
        for entry in reading.income:
            # Sem data de pagamento, só os recentes: anúncio velho não vai cair.
            day = entry.payment_date or entry.record_date
            if entry.status != "announced" or not self._today - _YEAR <= day <= latest:
                continue
            asset = reading.assets[entry.asset_id]
            rows.append(
                out.UpcomingOut(
                    key=asset["symbol"],
                    name=asset["name"],
                    asset_class=asset["asset_class"],
                    kind=entry.kind,
                    date=entry.payment_date,
                    amount=_money(entry.known_amount),
                    basis="announced",
                    tax={"exempt": "exempt", "unknown": "unknown"}.get(
                        entry.tax_status, "deducted"
                    ),
                )
            )
        rows += [
            paper_ending(paper)
            for paper in papers
            if paper.maturity and self._today <= paper.maturity <= latest
        ]
        return sorted(rows, key=lambda row: (row.date or date.max, -row.amount, row.key))

    # Projeção

    def _projections(
        self,
        reading: PortfolioReading,
        items: list[_Item],
        total: float,
        cdi: float | None,
    ) -> list[out.ProjectionOut]:
        if not total:
            return []
        forecasts = self._current_forecasts([i.asset_id for i in items if i.asset_id])
        projected = (
            self._projection(months, reading, items, total, forecasts, cdi) for months in _HORIZONS
        )
        return [projection for projection in projected if projection]

    def _current_forecasts(self, asset_ids: list[int]) -> dict[int, dict[int, AssetForecastOut]]:
        """Forecasts by asset and horizon."""
        try:
            latest = self._forecasts.latest(asset_ids)
        except APIError as error:
            if not is_missing_table(error):
                raise
            return {}
        oldest = self._last_session - _FORECAST_AGE
        return {
            asset_id: {f.horizon_sessions: f for f in rows if f.reference_date >= oldest}
            for asset_id, rows in latest.items()
        }

    def _projection(
        self,
        months: int,
        reading: PortfolioReading,
        items: list[_Item],
        total: float,
        forecasts: dict[int, dict[int, AssetForecastOut]],
        cdi: float | None,
    ) -> out.ProjectionOut | None:
        sessions = _HORIZONS[months]
        used = [f[sessions] for f in forecasts.values() if sessions in f]
        target = max(
            (forecast.target_date for forecast in used),
            default=session_after(self._last_session, sessions),
        )
        ranges: dict[int, Range] = {}
        fixed = covered = 0.0
        left_out = []
        for item in items:
            forecast = forecasts.get(item.asset_id, {}).get(sessions)
            if forecast:
                # Em proporção: o preço guardado muda de escala em um desdobramento.
                scale = item.value / forecast.reference_price
                ranges[item.asset_id] = Range(
                    forecast.lower * scale, forecast.median * scale, forecast.upper * scale
                )
            elif reason := _why_not(item, cdi):
                left_out.append(_not_projected(item, reason))
                continue
            else:
                fixed += self._earned(item, sessions, target, cdi)
            covered += item.value
        if not covered:
            return None
        adjusted = {i: [(day, adj) for day, _, adj in reading.bars[i]] for i in ranges}
        whole = combine(ranges, adjusted)
        step = 10 ** max(math.floor(math.log10(covered)) - 2, 0)

        def rounded(amount: float) -> float:
            return float(round(amount / step) * step)

        base = rounded(covered)
        lower, middle, upper = (
            rounded(x + fixed) for x in (whole.lower, whole.middle, whole.upper)
        )
        represents = covered >= total / 2
        # Sem o arredondamento da parte coberta: o gráfico já arredonda o que escreve.
        moves = {
            "lower": whole.lower + fixed - covered,
            "middle": whole.middle + fixed - covered,
            "upper": whole.upper + fixed - covered,
        }
        return out.ProjectionOut(
            horizon_months=months,
            horizon_sessions=sessions,
            target_date=target,
            confidence_pct=round(100 * EXPECTED_RATE),
            covered_value=base,
            covered_pct=_ratio(covered, total),
            represents_portfolio=represents,
            lower=lower,
            middle=middle,
            upper=upper,
            lower_change=lower - base,
            middle_change=middle - base,
            upper_change=upper - base,
            lower_change_pct=round(100 * ((whole.lower + fixed) / covered - 1), 1),
            middle_change_pct=round(100 * ((whole.middle + fixed) / covered - 1), 1),
            upper_change_pct=round(100 * ((whole.upper + fixed) / covered - 1), 1),
            whole=out.WholeRangeOut(
                **{name: float(round(total + change)) for name, change in moves.items()},
                **{f"{name}_pct": round(100 * c / total, 1) for name, c in moves.items()},
            )
            if represents
            else None,
            uses_historical_ranges=any(forecast.is_fallback for forecast in used),
            left_out=left_out,
        )

    def _earned(self, item: _Item, sessions: int, target: date, cdi: float | None) -> float:
        """Value of a paper at ``target``; after it ends, the money stays still."""
        rate, maturity = item.paper.annual_rate, item.paper.maturity
        share = 1.0
        if maturity and maturity < target:
            share = max((maturity - self._today).days, 0) / (target - self._today).days
        return grown(item.value, cdi if rate is None else float(rate), sessions * share)


def _with_missing(
    days: list[date], months: list[out.WealthMonthOut]
) -> list[out.WealthMonthOut | out.MonthBeforeStartOut]:
    """One month for each day, in order; the ones before the portfolio say so."""
    known = {month.month: month for month in months}
    return [
        known.get(f"{day:%Y-%m}") or out.MonthBeforeStartOut(month=f"{day:%Y-%m}", until=day)
        for day in days
    ]


def exchange_day(reading: PortfolioReading) -> out.DayChangeOut | None:
    """What moved the last session, compared only with what is held on the exchange."""
    return _last_session(reading, sum(item.value for item in _exchange_items(reading)))


def _last_session(reading: PortfolioReading, total: float) -> out.DayChangeOut | None:
    if len(reading.sessions) < 2:
        return None
    previous, last = reading.sessions[-2:]
    closes = {
        asset_id: dict((day, close) for day, close, _ in rows[-10:])
        for asset_id, rows in reading.bars.items()
    }
    held = reading.history.held_on(last)
    moved = held | reading.history.held_on(previous)
    changes = to_cents(
        {
            asset_id: amount
            for asset_id, amount in reading.history.day_contributions(previous, last).items()
            # Comprado e vendido no mesmo pregão também conta.
            if last in closes[asset_id] and (asset_id in moved or round(amount, 2))
        }
    )
    change = _money(sum(changes.values()))
    items = []
    for asset_id, amount in sorted(changes.items(), key=lambda pair: (-pair[1], pair[0])):
        asset, known = reading.assets[asset_id], closes[asset_id]
        before = [known[day] for day in sorted(known) if day < last]
        items.append(
            out.DayItemOut(
                symbol=asset["symbol"],
                name=asset["name"],
                asset_class=asset["asset_class"],
                change=amount,
                change_pct=round(100 * (known[last] / before[-1] - 1), 2) if before else None,
            )
        )
    return out.DayChangeOut(
        session_date=last,
        previous_date=previous,
        change=change,
        change_pct=_ratio(change, total - change) if total > change else None,
        items=items,
        without_close=sorted(
            reading.assets[asset_id]["symbol"] for asset_id in held if last not in closes[asset_id]
        ),
    )


def paper_ending(paper: OffExchangePosition) -> out.UpcomingOut:
    """The end of a paper, after tax when there is a rule for it."""
    amount, tax = paper.maturity_value, paper.maturity_tax
    taxed = "unknown" if amount is None or tax is None else "deducted" if tax else "exempt"
    return out.UpcomingOut(
        key=paper.key,
        name=paper.name,
        asset_class=paper.asset_class,
        kind="maturity",
        date=paper.maturity,
        amount=_money(paper.value if amount is None else amount - (tax or 0)),
        basis="current_value" if amount is None else "estimated",
        tax=taxed,
    )


def _exchange_items(reading: PortfolioReading) -> list[_Item]:
    items = []
    for asset_id, position in reading.held.items():
        if asset_id not in reading.bars:
            continue
        day, close, _ = reading.bars[asset_id][-1]
        asset = reading.assets[asset_id]
        items.append(
            _Item(
                key=asset["symbol"],
                name=asset["name"],
                asset_class=out.AssetClass(asset["asset_class"]),
                value=float(position.quantity) * close,
                invested=None if position.cost is None else float(position.cost),
                value_date=day,
                asset_id=asset_id,
            )
        )
    return items


def _paper_item(paper: OffExchangePosition) -> _Item:
    return _Item(
        key=paper.key,
        name=paper.name,
        asset_class=paper.asset_class,
        value=float(paper.value),
        invested=float(paper.invested),
        value_date=paper.value_date,
        is_estimated=paper.basis is not ValueBasis.REPORTED,
        paper=paper,
    )


def _classes(items: list[_Item], total: float) -> list[out.WealthClassOut]:
    by_class: dict[out.WealthClass, list[_Item]] = defaultdict(list)
    for item in items:
        by_class[item.asset_class].append(item)
    rows = []
    for asset_class, members in by_class.items():
        value = sum(item.value for item in members)
        known = [item for item in members if item.invested is not None]
        invested = sum(item.invested for item in known)
        result = sum(item.value for item in known) - invested if known else None
        rows.append(
            out.WealthClassOut(
                asset_class=asset_class,
                value=_money(value),
                weight_pct=_ratio(value, total) or 0.0,
                invested=_money(invested),
                result=_money(result),
                result_pct=_ratio(result, invested),
                items_count=len(members),
                value_date=max(item.value_date for item in members),
                oldest_value_date=min(item.value_date for item in members),
                is_estimated=any(item.is_estimated for item in members),
            )
        )
    return sorted(rows, key=lambda row: -row.value)


def _incomplete(reading: PortfolioReading, items: list[_Item]) -> list[out.IncompleteItemOut]:
    rows = []
    for asset_id, position in reading.held.items():
        if asset_id not in reading.bars:
            asset = reading.assets[asset_id]
            rows.append(
                out.IncompleteItemOut(
                    key=asset["symbol"],
                    name=asset["name"],
                    asset_class=asset["asset_class"],
                    reason="no_price",
                    invested=_money(position.cost),
                )
            )
    for item in items:
        at_cost = item.paper is not None and item.paper.basis is ValueBasis.COST
        if item.invested is None or at_cost:
            rows.append(
                out.IncompleteItemOut(
                    key=item.key,
                    name=item.name,
                    asset_class=item.asset_class,
                    reason=_why_at_cost(item.paper) if at_cost else "no_cost",
                    invested=_money(item.invested),
                )
            )
    return rows


def _why_at_cost(paper: OffExchangePosition) -> str:
    if paper.asset_class is OffExchangeClass.FUND:
        return "no_quota"
    return "no_rate" if paper.needs_rate else "no_index"


def _without_history(reading: PortfolioReading, start: date) -> list[str]:
    """Assets without any price that were held or moved since ``start``."""
    moved = {
        t.asset_id for t in reading.transactions if not t.kind.is_cash and t.trade_date > start
    }
    return sorted(
        asset["symbol"]
        for asset_id, asset in reading.assets.items()
        if asset_id not in reading.bars and (asset_id in reading.held or asset_id in moved)
    )


def _why_not(item: _Item, cdi: float | None) -> str | None:
    """Reason an item without a forecast cannot be projected by its rate either."""
    if item.asset_class is not OffExchangeClass.FIXED_INCOME:
        return "no_forecast"
    if item.paper.basis is ValueBasis.COST or (item.paper.annual_rate is None and cdi is None):
        return "no_rate"
    return None


def _not_projected(item: _Item, reason: str) -> out.NotProjectedOut:
    return out.NotProjectedOut(
        key=item.key,
        name=item.name,
        asset_class=item.asset_class,
        value=_money(item.value),
        reason=reason,
    )


def _money(value) -> float | None:
    return None if value is None else round(float(value), 2)


def _ratio(part: float | None, whole: float) -> float | None:
    return None if part is None or not whole else round(100 * part / whole, 2)
