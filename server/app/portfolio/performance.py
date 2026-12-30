"""Time-weighted return of a portfolio, next to CDI and Ibovespa.

Each session gets its own return, with deposits and withdrawals taken out of it, and the
sessions are chained. That is what makes the result comparable with an index: putting more
money in does not count as profit.

The stored prices are already divided by every later split, while quantities are the ones
of the day. Multiplying a past quantity by the later split ratios puts both on one scale.
"""

from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from app.portfolio.ledger import Step, walk
from app.portfolio.models import Transaction

# (data, fechamento) em ordem crescente.
Prices = Sequence[tuple[date, float]]


@dataclass(frozen=True, slots=True)
class DayResult:
    """One session of the portfolio. ``change`` is a fraction (0.01 is 1%)."""

    session: date
    value: float
    change: float


@dataclass(slots=True)
class _AssetDay:
    """What happened to one asset between two sessions."""

    bought: float = 0.0
    sold: float = 0.0
    in_kind: float = 0.0  # valor das unidades que entraram ou saíram sem negócio


class _Track:
    """Quantities of one asset over time, on the scale of the stored prices."""

    def __init__(self, prices: Prices, steps: list[Step]):
        self.prices = prices
        self.steps = steps
        self._price_dates = [day for day, _ in prices]
        self._step_dates = [step.transaction.trade_date for step in steps]
        # Quantas unidades de hoje vale cada unidade antes do lançamento i.
        self._scale = [1.0] * (len(steps) + 1)
        for i in range(len(steps) - 1, -1, -1):
            self._scale[i] = self._scale[i + 1] * float(steps[i].split_ratio)

    def price(self, day: date) -> float | None:
        """Last close up to ``day``; before the first one, the last traded price."""
        position = bisect_right(self._price_dates, day)
        if position:
            return self.prices[position - 1][1]
        for i in range(bisect_right(self._step_dates, day) - 1, -1, -1):
            traded = self.steps[i].transaction.price
            if traded:
                return float(traded) / self._scale[i + 1]
        return None

    def value(self, day: date) -> float:
        count = bisect_right(self._step_dates, day)
        if not count:
            return 0.0
        units = float(self.steps[count - 1].position.quantity) * self._scale[count]
        return units * (self.price(day) or 0.0)

    def between(self, previous: date, day: date) -> _AssetDay:
        """Flows after ``previous`` and up to ``day``."""
        flows = _AssetDay()
        first = bisect_right(self._step_dates, previous)
        for i in range(first, bisect_right(self._step_dates, day)):
            step = self.steps[i]
            flows.bought += float(step.bought)
            flows.sold += float(step.sold)
            if step.units_in_kind:
                if step.sold:  # venda sem história: entra pelo preço da venda
                    price = float(step.transaction.price)
                else:
                    price = (self.price(day) or 0.0) * self._scale[i + 1]
                flows.in_kind += float(step.units_in_kind) * price
        return flows


class PortfolioHistory:
    """Daily value and return of a portfolio.

    Args:
        transactions: Every transaction, of any date.
        prices: Closes by asset. Assets without any are left out of the history.
        income: ``(day, net amount)`` of each payout, on the day the price dropped for it
            when known, or on the day it was paid.
    """

    def __init__(
        self,
        transactions: Iterable[Transaction],
        prices: Mapping[int, Prices],
        income: Iterable[tuple[date, float]] = (),
    ):
        steps: dict[int, list[Step]] = {}
        for step in walk(transactions):
            steps.setdefault(step.transaction.asset_id, []).append(step)
        self._tracks = {
            asset_id: _Track(prices[asset_id], asset_steps)
            for asset_id, asset_steps in steps.items()
            if prices.get(asset_id)
        }
        self._income = sorted(income)
        self._income_dates = [day for day, _ in self._income]

    @property
    def first_day(self) -> date | None:
        """Day of the first transaction of an asset with prices."""
        return min(
            (track.steps[0].transaction.trade_date for track in self._tracks.values()),
            default=None,
        )

    def results(self, sessions: Sequence[date]) -> list[DayResult]:
        """Results of consecutive sessions; the first one is only the starting point."""
        results = []
        for i, session in enumerate(sessions):
            value = sum(track.value(session) for track in self._tracks.values())
            if i == 0:
                results.append(DayResult(session, value, 0.0))
                continue
            previous = results[-1]
            days = [track.between(previous.session, session) for track in self._tracks.values()]
            change = _change(
                start=previous.value,
                end=value - sum(day.in_kind for day in days),
                bought=sum(day.bought for day in days),
                sold=sum(day.sold for day in days),
                income=self._income_between(previous.session, session),
            )
            results.append(DayResult(session, value, change))
        return results

    def day_contributions(self, previous: date, session: date) -> dict[int, float]:
        """How much money each asset made or lost in one session, trades discounted."""
        contributions = {}
        for asset_id, track in self._tracks.items():
            flows = track.between(previous, session)
            contributions[asset_id] = (
                track.value(session)
                - track.value(previous)
                - flows.in_kind
                - flows.bought
                + flows.sold
            )
        return contributions

    def _income_between(self, previous: date, session: date) -> float:
        first, last = (bisect_right(self._income_dates, day) for day in (previous, session))
        return sum(amount for _, amount in self._income[first:last])


def _change(start: float, end: float, bought: float, sold: float, income: float) -> float:
    """Return of one session.

    Money coming in is invested from the start of the day; money going out leaves at the
    end. Purchases paid by sales of the same day are neither.
    """
    deposit = bought - sold
    if deposit >= 0 and start + deposit > 0:
        return (end + income) / (start + deposit) - 1
    if start > 0:
        return (end - deposit + income) / start - 1
    if bought > 0:  # comprou e vendeu tudo no mesmo dia, partindo do zero
        return (end + sold + income) / bought - 1
    return 0.0


def accumulate(changes: Iterable[float]) -> list[float]:
    """Chain returns: fractions per session into the accumulated fraction."""
    total, accumulated = 1.0, []
    for change in changes:
        total *= 1 + change
        accumulated.append(total - 1)
    return accumulated


def cdi_accumulated(rates: Prices, sessions: Sequence[date]) -> list[float]:
    """CDI since the first session. The rate of a day pays from that day to the next."""
    dates = [day for day, _ in rates]
    first = bisect_left(dates, sessions[0])
    total, position, accumulated = 1.0, first, []
    for session in sessions:
        while position < len(dates) and dates[position] < session:
            total *= 1 + rates[position][1] / 100
            position += 1
        accumulated.append(total - 1)
    return accumulated


def index_accumulated(closes: Prices, sessions: Sequence[date]) -> list[float | None]:
    """Change of an index since the first session; ``None`` without a starting value."""
    dates = [day for day, _ in closes]

    def close(session: date) -> float | None:
        position = bisect_right(dates, session)
        return closes[position - 1][1] if position else None

    start = close(sessions[0])
    if start is None:
        return [None] * len(sessions)
    return [close(session) / start - 1 for session in sessions]
