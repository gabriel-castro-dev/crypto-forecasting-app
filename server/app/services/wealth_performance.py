"""What everything in a portfolio earned in a period, next to the CDI and the Ibovespa.

The same money, on the same days, is applied in each index (ADR-0016). The start screen and
the performance screen read the account and the comparison from here.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from app.market_data.models import AssetClass, Benchmark
from app.portfolio.fixed_income import CdiIndex
from app.portfolio.off_exchange import IdleMoney
from app.portfolio.wealth import (
    Flow,
    PeriodAccount,
    average_capital,
    index_growth,
    month_ends,
    monthly,
    period_account,
    same_money,
    spread_days,
    to_cents,
    without_idle,
)
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.schemas import wealth as out
from app.services.wealth_reading import (
    WealthReading,
    informed_days,
    money,
    without_history,
)

# Folga para achar o último valor de um índice antes do começo, com feriados seguidos.
_LOOKBACK = timedelta(days=15)
# Índice mais velho que isto não conta o fim do período.
_INDEX_AGE = timedelta(days=10)
_MIN_SESSIONS = 20
_MAX_POINTS = 260
_DAY = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class _Moving:
    """The money whose value moves, in a period that starts at the end of ``start``."""

    start: date
    start_value: float
    moves: list[Flow]
    idle: list[IdleMoney]

    @property
    def first_day(self) -> date | None:
        """First day with money in it."""
        if self.start_value:
            return self.start
        return min((day for day, amount in self.moves if amount > 0), default=None)

    @property
    def idle_value(self) -> float:
        return sum(float(money.value) for money in self.idle)


class WealthPerformance:
    def __init__(self, benchmarks: BenchmarksRepository, today: date, sessions: list[date]):
        """
        Args:
            sessions: Closed sessions, oldest first.
        """
        self._benchmarks = benchmarks
        self._today = today
        self._sessions = sessions

    def start_of(self, period: out.Period) -> date | None:
        """Day at whose end the period starts; ``None`` for since the beginning."""
        if period == "all":
            return None
        if period == "ytd":
            return self._today.replace(month=1, day=1) - _DAY
        months = 6 if period == "6m" else 12
        return (pd.Timestamp(self._today) - pd.DateOffset(months=months)).date()

    def cdi(self, start: date) -> CdiIndex:
        return CdiIndex(self._history(Benchmark.CDI, start))

    def year_against_cdi(
        self, wealth: WealthReading, account: PeriodAccount, start: date, cdi: CdiIndex
    ) -> out.CdiComparisonOut | None:
        moving = self._moving(wealth, account.previous_value, start)
        if self._mostly_idle(wealth, moving) or not self._reaches(cdi, moving):
            return None
        days = [start, self._today]
        would = money(same_money(moving.start_value, moving.moves, cdi.growth, days)[-1])
        return out.CdiComparisonOut(
            earned=would,
            difference=money(account.earned - would),
            until=cdi.known_until(self._today),
        )

    def answer(
        self, portfolio_id: str, wealth: WealthReading, period: out.Period
    ) -> out.WealthPerformanceOut:
        common = {
            "portfolio_id": portfolio_id,
            "until": self._today,
            "unavailable_classes": wealth.unavailable,
        }
        if not wealth.flows:
            left_out = without_history(wealth.exchange, date.min)
            return out.WealthPerformanceOut(
                period="all", periods=["all"], left_out=left_out, **common
            )
        first = min(day for day, _ in wealth.flows)
        periods = self._periods(first)
        # Período maior que a história é a história toda.
        period = period if period in periods else "all"
        start = self.start_of(period) or first - _DAY
        ends = [day for day in self._month_ends(start) if day > start]
        days = [start, *ends]
        balances = [
            wealth.exchange.history.balances(days),
            *(book.history(days) for book in wealth.books.values()),
        ]
        months = monthly(days, balances, wealth.flows, wealth.total, wealth.payouts)
        account = period_account(months)
        moving = self._moving(wealth, account.previous_value, start)
        cdi = self.cdi(start)
        reason = self._why_not(wealth, moving, cdi)
        stopped = {idle.key for idle in moving.idle}
        return out.WealthPerformanceOut(
            period=period,
            periods=periods,
            start_date=max(start, first),
            account=out.PeriodAccountOut(
                previous_value=account.previous_value,
                contributions=account.contributions,
                earned=account.earned,
                income=account.income,
                value=account.value,
            ),
            classes=self._classes(wealth, moving, account),
            comparison=self._comparison(wealth, moving, account, cdi)
            if reason is None and moving.first_day
            else None,
            no_comparison_reason=reason,
            idle=[
                out.IdleOut(
                    key=idle.key,
                    name=idle.name,
                    asset_class=idle.asset_class,
                    value=money(idle.value),
                    since=idle.since,
                    reason=idle.reason,
                )
                for idle in sorted(moving.idle, key=lambda idle: (-idle.value, idle.key))
                if idle.value
            ],
            tax_free_kinds=sorted(
                {p.kind for p in wealth.papers if p.is_tax_free and p.key not in stopped}
            ),
            left_out=without_history(wealth.exchange, start),
            has_informed_positions=any(day > start for day in informed_days(wealth.exchange)),
            income_has_gross=wealth.has_gross_payouts(start),
            is_estimated=any(day.is_estimated for day in balances[0]),
            **common,
        )

    # Período

    def _periods(self, first: date) -> list[out.Period]:
        """Those that begin after the portfolio did, and the whole history."""
        found: dict[date, out.Period] = {}
        for period in ("6m", "ytd", "12m"):
            start = self.start_of(period)
            if first < start:
                found.setdefault(start, period)
        return [*found.values(), "all"]

    def _month_ends(self, start: date) -> list[date]:
        months = (self._today.year - start.year) * 12 + self._today.month - start.month
        return month_ends(self._today, months)

    def _moving(self, wealth: WealthReading, start_value: float, start: date) -> _Moving:
        idle = [
            stopped for book in wealth.books.values() for stopped in book.idle(start, self._today)
        ]
        # O provento foi para o banco: a carteira não rendeu sobre ele.
        paid = [(day, -amount) for day, amount in wealth.payouts]
        moves = self._within(start, [*wealth.flows, *paid])
        return _Moving(start, *without_idle(start_value, moves, idle), idle)

    def _within(self, start: date, moves: Sequence[Flow]) -> list[Flow]:
        return [(day, amount) for day, amount in moves if start < day <= self._today]

    # Comparação

    def _why_not(self, wealth: WealthReading, moving: _Moving, cdi: CdiIndex) -> str | None:
        """What keeps the comparison from saying something true."""
        if self._mostly_unpriced(wealth):
            return "no_prices"
        if self._mostly_idle(wealth, moving):
            return "idle_money"
        if moving.first_day is None:
            return None
        if sum(day > moving.start for day in self._sessions[-_MIN_SESSIONS:]) < _MIN_SESSIONS:
            return "short_history"
        return None if self._reaches(cdi, moving) else "no_cdi"

    @staticmethod
    def _mostly_idle(wealth: WealthReading, moving: _Moving) -> bool:
        return moving.idle_value > wealth.total / 2

    @staticmethod
    def _mostly_unpriced(wealth: WealthReading) -> bool:
        held, bars = wealth.exchange.held, wealth.exchange.bars
        unpriced = [position for asset_id, position in held.items() if asset_id not in bars]
        return bool(unpriced) and sum(float(p.cost or 0) for p in unpriced) >= wealth.total

    def _reaches(self, cdi: CdiIndex, moving: _Moving) -> bool:
        """Whether the CDI is known for the whole period."""
        first = moving.first_day
        if first is None or not cdi.covers(first):
            return False
        return self._today - cdi.known_until(self._today) <= _INDEX_AGE

    def _comparison(
        self, wealth: WealthReading, moving: _Moving, account: PeriodAccount, cdi: CdiIndex
    ) -> out.ComparisonOut:
        start = moving.start
        days = spread_days(start, self._sessions, self._today, _MAX_POINTS)
        average = average_capital(
            moving.start_value,
            moving.moves,
            start if account.previous_value else min(day for day, _ in wealth.flows),
            self._today,
        )

        def line(earned: float) -> out.EarnedOut:
            return out.EarnedOut(earned=money(earned), earned_pct=_percent(money(earned), average))

        at_cdi = same_money(moving.start_value, moving.moves, cdi.growth, days)
        closes = self._ibov(wealth, moving)
        at_ibov = closes and same_money(
            moving.start_value, moving.moves, index_growth(closes), days
        )
        earned = [*self._earned(wealth, days, account.previous_value)[:-1], account.earned]
        return out.ComparisonOut(
            covered_pct=round(100 * (1 - moving.idle_value / wealth.total), 1)
            if wealth.total
            else 100.0,
            average_capital=money(average),
            portfolio=line(account.earned),
            cdi=line(at_cdi[-1]),
            ibov=line(at_ibov[-1]) if at_ibov else None,
            points=[
                out.EarnedPointOut(
                    date=day,
                    portfolio=money(earned[i]),
                    cdi=money(at_cdi[i]),
                    ibov=money(at_ibov[i]) if at_ibov else None,
                )
                for i, day in enumerate(days)
            ],
        )

    def _earned(self, wealth: WealthReading, days: list[date], start_value: float) -> list[float]:
        """What the portfolio made since ``days[0]``, at the end of each day."""
        books = [
            wealth.exchange.history.balances(days),
            *(book.history(days) for book in wealth.books.values()),
        ]
        payouts, earned = sorted(wealth.payouts), []
        put_in = received = 0.0
        position = sum(day <= days[0] for day, _ in payouts)
        for i, day in enumerate(days):
            if i:
                put_in += sum(float(book[i].net_flow) for book in books)
            while position < len(payouts) and payouts[position][0] <= day:
                received += payouts[position][1]
                position += 1
            value = sum(float(book[i].value) for book in books)
            earned.append(value - start_value - put_in + received)
        return earned

    def _ibov(self, wealth: WealthReading, moving: _Moving) -> list[Flow] | None:
        """Closes of the index; ``None`` without anything on the exchange in the period."""
        history, start = wealth.exchange.history, moving.start
        if not history.held_on(start) and not self._within(start, history.flows()):
            return None
        closes = self._history(Benchmark.IBOV, start)
        if not closes or closes[0][0] > moving.first_day:
            return None
        return closes if self._today - closes[-1][0] <= _INDEX_AGE else None

    def _history(self, code: Benchmark, start: date) -> list[Flow]:
        rows = self._benchmarks.history(code, start - _LOOKBACK)
        return [(date.fromisoformat(row["date"]), float(row["value"])) for row in rows]

    # De onde veio

    def _classes(
        self, wealth: WealthReading, moving: _Moving, account: PeriodAccount
    ) -> list[out.EarnedClassOut]:
        """What each class made. The amounts add up to ``earned``, to the cent."""
        start, history = moving.start, wealth.exchange.history
        since = start if account.previous_value else min(day for day, _ in wealth.flows)
        found: dict[out.WealthClass, tuple[float, list[Flow], list[Flow]]] = {}
        for asset_class in AssetClass:
            ids = {
                asset_id
                for asset_id, asset in wealth.exchange.assets.items()
                if asset["asset_class"] == asset_class
            }
            value = history.balances([start], ids)[0].value
            paid = [
                (entry.payment_date, float(entry.known_amount))
                for entry in wealth.exchange.income
                if entry.asset_id in ids and entry.status == "paid" and entry.payment_date
            ]
            found[asset_class] = (value, history.flows(ids), paid)
        for off_class, book in wealth.books.items():
            flows = [(day, float(amount)) for day, amount in book.flows()]
            found[off_class] = (float(book.history([start])[0].value), flows, [])

        earned, averages = {}, {}
        for asset_class, (value, flows, paid) in found.items():
            flows, paid = self._within(start, flows), self._within(start, paid)
            if not value and not flows and not paid:
                continue
            now = sum(item.value for item in wealth.items if item.asset_class == asset_class)
            received = sum(amount for _, amount in paid)
            earned[asset_class] = now - value - sum(amount for _, amount in flows) + received
            averages[asset_class] = average_capital(
                *without_idle(
                    value,
                    [*flows, *((day, -amount) for day, amount in paid)],
                    [idle for idle in moving.idle if idle.asset_class == asset_class],
                ),
                since,
                self._today,
            )
        rows = [
            out.EarnedClassOut(
                asset_class=asset_class,
                earned=amount,
                earned_pct=_percent(amount, averages[asset_class]),
            )
            for asset_class, amount in to_cents(earned, account.earned).items()
        ]
        return sorted(rows, key=lambda row: -row.earned)


def _percent(amount: float, whole: float | None) -> float | None:
    return None if whole is None else round(100 * amount / whole, 2)
