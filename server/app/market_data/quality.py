"""Checks applied to daily bars before they are stored."""

from collections.abc import Collection
from datetime import date

from app.market_data.models import DailyBar

# Diferença relativa: abaixo do menor provento relevante, acima do ruído da fonte.
_ADJUSTMENT_TOLERANCE = 1e-4
_SUSPECT_CHANGE = 0.4


def keep_valid(bars: list[DailyBar], sessions: Collection[date]) -> list[DailyBar]:
    """Drop bars outside the calendar or with impossible prices."""
    return [
        bar
        for bar in bars
        if bar.trade_date in sessions
        and min(bar.open, bar.high, bar.low, bar.close, bar.adj_close) > 0
        and bar.high >= bar.low
        and bar.volume >= 0
    ]


def suspect_jumps(bars: list[DailyBar]) -> list[tuple[date, float]]:
    """Sessions whose adjusted close moved so much that a person should look.

    They are reported, not discarded: real crashes of this size happen.
    """
    jumps = []
    for previous, current in zip(bars, bars[1:], strict=False):
        change = current.adj_close / previous.adj_close - 1
        if abs(change) >= _SUSPECT_CHANGE:
            jumps.append((current.trade_date, change))
    return jumps


def was_readjusted(stored: dict[date, tuple[float, float]], fetched: list[DailyBar]) -> bool:
    """Tell whether a split or payout rewrote prices we already stored.

    Args:
        stored: ``(close, adj_close)`` by session.
        fetched: Fresh bars covering the same period.

    Returns:
        True when any shared session differs, or when none is shared and
        continuity cannot be verified.
    """
    shared = [bar for bar in fetched if bar.trade_date in stored]
    if not shared:
        return True
    return any(
        abs(new / old - 1) > _ADJUSTMENT_TOLERANCE
        for bar in shared
        for new, old in zip((bar.close, bar.adj_close), stored[bar.trade_date], strict=True)
    )
