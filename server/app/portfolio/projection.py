"""One probable range for the whole portfolio, from the ranges of its parts.

Adding every minimum would suppose that everything falls together; treating the assets as
independent would suppose that they never do. The width of the portfolio is in between: the
widths of the assets combined through the correlation they had, moved part of the way to 1
because assets fall together more than they rise together. Method, tests and limits in
``docs/fases/2026-12-30-patrimonio-e-avisos.md``.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from app.portfolio.performance import Prices

# Menos que isso não mede correlação: o par conta como se andasse junto.
_MIN_SESSIONS = 60
_TOWARDS_ONE = 0.25


@dataclass(frozen=True, slots=True)
class Range:
    """Amounts of money at the end of the horizon."""

    lower: float
    middle: float
    upper: float


def correlations(prices: Sequence[Prices]) -> np.ndarray:
    """How much the daily changes of each pair go together, from 0 to 1.

    A negative correlation counts as zero: a protection seen in one year is not promised
    for the next.
    """
    count = len(prices)
    series = [pd.Series(dict(rows), dtype=float) for rows in prices]
    changes = pd.concat(series, axis=1, keys=range(count)).sort_index()
    changes = np.log(changes).diff()
    measured = changes.corr(min_periods=_MIN_SESSIONS).fillna(1.0).clip(0, 1).to_numpy(copy=True)
    np.fill_diagonal(measured, 1.0)
    return measured + _TOWARDS_ONE * (1 - measured)


def combine(ranges: Mapping[int, Range], prices: Mapping[int, Prices]) -> Range:
    """Range of the sum of several assets. ``prices`` are adjusted for payouts."""
    if not ranges:
        return Range(0.0, 0.0, 0.0)
    together = correlations([prices.get(asset_id, []) for asset_id in ranges])
    middle = sum(r.middle for r in ranges.values())
    down = np.array([r.middle - r.lower for r in ranges.values()])
    up = np.array([r.upper - r.middle for r in ranges.values()])
    return Range(
        lower=middle - float(np.sqrt(down @ together @ down)),
        middle=middle,
        upper=middle + float(np.sqrt(up @ together @ up)),
    )


def grown(value: float, annual_rate: float, sessions: float) -> float:
    """Value after earning a yearly rate, in the 252 sessions of the Brazilian market."""
    return value * (1 + annual_rate) ** (sessions / 252)
