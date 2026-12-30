"""Sessions in which an asset moved much more, or much less, than its market."""

import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

HISTORY = 60
_DEVIATIONS = 2
# Sem um mínimo, um ETF que copia o índice teria "variação forte" de 0,1%.
_MIN_EXCESS = 0.01


@dataclass(frozen=True, slots=True)
class Close:
    """``price`` is what screens show; ``adjusted`` also discounts payouts."""

    day: date
    price: float
    adjusted: float


@dataclass(frozen=True, slots=True)
class Move:
    """One strong session. Returns are in percent; ``previous_day`` is the close it starts from."""

    day: date
    previous_day: date
    return_pct: float
    benchmark_return_pct: float | None


def strong_moves(
    closes: Sequence[Close], benchmark: Mapping[date, float] | None = None
) -> list[Move]:
    """Strong sessions, newest first.

    A session is strong when its return minus the benchmark's is over 2 standard deviations
    of that difference in the 60 sessions before it, and at least 1 percentage point. The
    adjusted price decides, so a payout is not a fall.

    Args:
        closes: Oldest first.
        benchmark: Closing value by day; ``None`` compares the asset with itself only.
            Sessions without a value for both days are skipped.
    """
    found = []
    excesses: list[float] = []
    for previous, current in zip(closes, closes[1:]):
        reference = 0.0
        if benchmark is not None:
            if previous.day not in benchmark or current.day not in benchmark:
                continue
            reference = benchmark[current.day] / benchmark[previous.day] - 1
        excess = current.adjusted / previous.adjusted - 1 - reference
        history = excesses[-HISTORY:]
        excesses.append(excess)
        if len(history) < HISTORY or abs(excess) < _MIN_EXCESS:
            continue
        if abs(excess) > _DEVIATIONS * statistics.stdev(history):
            found.append(
                Move(
                    day=current.day,
                    previous_day=previous.day,
                    return_pct=round(100 * (current.price / previous.price - 1), 2),
                    benchmark_return_pct=None if benchmark is None else round(100 * reference, 2),
                )
            )
    return found[::-1]
