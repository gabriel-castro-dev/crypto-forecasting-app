"""Everything a person has in one place: by class, month by month and what may come next."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from app.market_data.calendar import closed_sessions
from app.portfolio.fixed_income import CdiIndex
from app.portfolio.off_exchange import OffExchangeClass, OffExchangePosition, ValueBasis
from app.portfolio.performance import Balance
from app.portfolio.wealth import Month, month_ends, monthly, period_account, to_cents
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.schemas import wealth as out
from app.services.asset_forecasts import AssetForecasts
from app.services.portfolio_service import PortfolioReading, PortfolioService
from app.services.wealth_performance import WealthPerformance
from app.services.wealth_projection import WealthProjection
from app.services.wealth_reading import (
    Item,
    OffExchangeBooks,
    WealthReader,
    WealthReading,
    exchange_items,
    informed_days,
    money,
    ratio,
    without_history,
)
from app.services.wealth_risk import WealthRisk

_BRASILIA = timezone(timedelta(hours=-3))
_YEAR = timedelta(days=365)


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
        now = now or datetime.now(timezone.utc)
        self._today = now.astimezone(_BRASILIA).date()
        sessions = closed_sessions(now)
        self._reader = WealthReader(portfolios, books, self._today)
        self._performance = WealthPerformance(benchmarks, self._today, sessions)
        self._risk = WealthRisk(benchmarks, self._today, sessions)
        self._projection = WealthProjection(forecasts, self._today, sessions[-1])

    def performance(self, portfolio_id: str, period: out.Period) -> out.WealthPerformanceOut:
        """Raises ``PortfolioError`` for a simulated portfolio."""
        wealth = self._reader.read(portfolio_id, self._performance.start_of(period))
        return self._performance.answer(portfolio_id, wealth, period)

    def risk(self, portfolio_id: str) -> out.WealthRiskOut:
        """Raises ``PortfolioError`` for a simulated portfolio."""
        return self._risk.answer(portfolio_id, self._reader.read(portfolio_id, self._risk.start))

    def wealth(self, portfolio_id: str, months: int) -> out.WealthOut:
        """Raises ``PortfolioError`` for a simulated portfolio: it is not wealth."""
        # A conta do ano precisa de todos os meses dele, mesmo quando a tela pede menos.
        days = month_ends(self._today, max(months, self._today.month))
        wealth = self._reader.read(portfolio_id, days[0])
        reading, items, total = wealth.exchange, wealth.items, wealth.total
        exchange = reading.history.balances(days)
        balances = [exchange, *(book.history(days) for book in wealth.books.values())]
        known = [item for item in items if item.invested is not None]
        invested = sum(item.invested for item in known)
        result = sum(item.value for item in known) - invested if known else None
        rows = monthly(days, balances, wealth.flows, total, wealth.payouts)
        shown = self._months(reading, exchange, rows)
        year_start = self._today.replace(month=1, day=1) - timedelta(days=1)
        cdi = self._performance.cdi(year_start) if wealth.flows or items else CdiIndex([])
        return out.WealthOut(
            portfolio_id=portfolio_id,
            name=reading.name,
            total=money(total),
            invested=money(invested),
            result=money(result),
            result_pct=ratio(result, invested),
            value_date=max((item.value_date for item in items), default=None),
            oldest_value_date=min((item.value_date for item in items), default=None),
            classes=_classes(items, total),
            unavailable_classes=wealth.unavailable,
            incomplete=_incomplete(reading, items),
            started_on=min((day for day, _ in wealth.flows), default=None),
            months=_with_missing(days[-months:], shown),
            history_left_out=without_history(reading, days[-months - 1]),
            day=_last_session(reading, total),
            year=self._year(wealth, rows, shown, cdi, year_start),
            upcoming=self._upcoming(reading, wealth.papers),
            projections=self._projection.ranges(reading, items, total, cdi.annual_rate),
        )

    def _months(
        self, reading: PortfolioReading, exchange: list[Balance], months: list[Month]
    ) -> list[out.WealthMonthOut]:
        informed = {f"{day:%Y-%m}" for day in informed_days(reading)}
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
                income=month.income,
                earned=month.earned,
                contributions_total=month.contributions_total,
                has_informed_positions=month.month in informed,
                is_estimated=month.month in estimated,
            )
            for month in months
        ]

    def _year(
        self,
        wealth: WealthReading,
        months: list[Month],
        shown: list[out.WealthMonthOut],
        cdi: CdiIndex,
        before: date,
    ) -> out.WealthYearOut | None:
        """The months of this year added up: the bars and the account tell the same story."""
        year = [month for month in months if month.until > before]
        if not year:
            return None
        account = period_account(year)
        rows = [row for row in shown if row.until > before]
        return out.WealthYearOut(
            year=self._today.year,
            start_date=max(before, min(day for day, _ in wealth.flows)),
            first_month=year[0].month,
            previous_value=account.previous_value,
            contributions=account.contributions,
            earned=account.earned,
            income=account.income,
            value=account.value,
            income_has_gross=wealth.has_gross_payouts(before),
            has_informed_positions=any(month.has_informed_positions for month in rows),
            is_estimated=any(month.is_estimated for month in rows),
            cdi=self._performance.year_against_cdi(wealth, account, before, cdi),
        )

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
                    amount=money(entry.known_amount),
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
    return _last_session(reading, sum(item.value for item in exchange_items(reading)))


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
    change = money(sum(changes.values()))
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
        change_pct=ratio(change, total - change) if total > change else None,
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
        amount=money(paper.value if amount is None else amount - (tax or 0)),
        basis="current_value" if amount is None else "estimated",
        tax=taxed,
    )


def _classes(items: list[Item], total: float) -> list[out.WealthClassOut]:
    by_class: dict[out.WealthClass, list[Item]] = defaultdict(list)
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
                value=money(value),
                weight_pct=ratio(value, total) or 0.0,
                invested=money(invested),
                result=money(result),
                result_pct=ratio(result, invested),
                items_count=len(members),
                value_date=max(item.value_date for item in members),
                oldest_value_date=min(item.value_date for item in members),
                is_estimated=any(item.is_estimated for item in members),
            )
        )
    return sorted(rows, key=lambda row: -row.value)


def _incomplete(reading: PortfolioReading, items: list[Item]) -> list[out.IncompleteItemOut]:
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
                    invested=money(position.cost),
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
                    invested=money(item.invested),
                )
            )
    return rows


def _why_at_cost(paper: OffExchangePosition) -> str:
    if paper.asset_class is OffExchangeClass.FUND:
        return "no_quota"
    return "no_rate" if paper.needs_rate else "no_index"
