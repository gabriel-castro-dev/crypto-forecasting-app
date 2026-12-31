"""How concentrated the portfolio is and how much it usually moves."""

import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from app.portfolio.performance import Prices

# Menos de três meses de pregões não descreve o movimento comum de uma carteira.
MIN_SESSIONS = 60


@dataclass(frozen=True, slots=True)
class Drawdown:
    """Largest fall between a peak and the lowest point after it, as fractions.

    ``to_recover`` is how much the portfolio still has to rise to reach that peak again;
    zero when it already did.
    """

    change: float
    start: date
    end: date
    to_recover: float


def daily_changes[Key](
    values: Mapping[Key, float], prices: Mapping[Key, Prices]
) -> dict[date, float]:
    """Daily changes the current holdings would have had, session by session.

    Uses today's weights on past prices: it answers how what the person has now behaves,
    even when it was bought last week. An asset without a price on some session leaves that
    session to the others.
    """
    moves: dict[date, list[tuple[float, float]]] = {}
    for asset_id, value in values.items():
        series = prices.get(asset_id, [])
        for (_, before), (day, after) in zip(series, series[1:]):
            moves.setdefault(day, []).append((value, after / before - 1))
    total = sum(values.values())
    return {
        day: sum(weight * move for weight, move in day_moves) / covered
        for day, day_moves in sorted(moves.items())
        # Dia em que mais da metade da carteira não tinha preço não representa a carteira.
        if (covered := sum(weight for weight, _ in day_moves)) > total / 2
    }


def typical_move(changes: Mapping[date, float]) -> float | None:
    """Move of an ordinary day, up or down: the median, which one crash does not distort."""
    if len(changes) < MIN_SESSIONS:
        return None
    return statistics.median(abs(change) for change in changes.values())


def beta(changes: Mapping[date, float], index: Prices) -> float | None:
    """How much the portfolio moves for each 1% of the index."""
    index_changes = {day: after / before - 1 for (_, before), (day, after) in zip(index, index[1:])}
    days = [day for day in changes if day in index_changes]
    if len(days) < MIN_SESSIONS:
        return None
    xs = [index_changes[day] for day in days]
    if len(set(xs)) < 2:
        return None
    return statistics.linear_regression(xs, [changes[day] for day in days]).slope


def max_drawdown(sessions: Sequence[date], accumulated: Sequence[float]) -> Drawdown | None:
    """Largest fall of an accumulated return; ``None`` when it never fell."""
    worst: Drawdown | None = None
    peak_index = 0
    for i, value in enumerate(accumulated):
        if value >= accumulated[peak_index]:
            peak_index = i
            continue
        change = (1 + value) / (1 + accumulated[peak_index]) - 1
        if worst is None or change < worst.change:
            worst = Drawdown(change, sessions[peak_index], sessions[i], 0.0)
    if worst is None:
        return None
    peak = 1 + accumulated[sessions.index(worst.start)]
    recovered = max(1 + value for value in accumulated[sessions.index(worst.end) :]) >= peak
    to_recover = 0.0 if recovered else peak / (1 + accumulated[-1]) - 1
    return Drawdown(worst.change, worst.start, worst.end, to_recover)
