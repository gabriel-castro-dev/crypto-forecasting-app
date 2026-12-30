"""Finds splits in the prices already collected.

``asset_splits`` has the ones the exchange announces, but the simulation has to undo what the
source did to the stored prices, on the day it did. A split makes the source divide every past
close by the same number, and payouts do not touch ``close``: comparing what is stored with
what just arrived tells the ratio.
"""

from datetime import date
from decimal import Decimal
from fractions import Fraction

from app.market_data.calendar import session_after
from app.market_data.models import DailyBar, Split

# As linhas novas são as últimas a ser regravadas: só elas têm com certeza a escala antiga.
_SESSIONS_COMPARED = 3
_SAME_RATIO = 0.002
# Correção de preço da fonte também muda o fechamento, mas pouco.
_SMALLEST_CHANGE = 0.009


def find_split(stored: dict[date, tuple[float, float]], fetched: list[DailyBar]) -> Split | None:
    """The split between the stored closes and the ones just fetched, if there was one.

    Its ex-date is the first session not stored yet. When several sessions arrive at once,
    or the source changes the scale a day early, the real date may be a few days away; the
    quantity and the prices stay coherent with each other.

    Args:
        stored: ``(close, adj_close)`` by session.
    """
    shared = [bar for bar in fetched if bar.trade_date in stored][-_SESSIONS_COMPARED:]
    if len(shared) < _SESSIONS_COMPARED:
        return None
    ratios = sorted(stored[bar.trade_date][0] / bar.close for bar in shared)
    ratio = ratios[len(ratios) // 2]
    if abs(ratio - 1) < _SMALLEST_CHANGE or ratios[-1] / ratios[0] - 1 > _SAME_RATIO:
        return None
    last = max(stored)
    ex_date = min((b.trade_date for b in fetched if b.trade_date > last), default=None)
    exact = Fraction(ratio).limit_denominator(100)
    if abs(float(exact) / ratio - 1) > _SAME_RATIO:
        return Split(ex_date or session_after(last, 1), Decimal(str(round(ratio, 6))))
    return Split(
        ex_date or session_after(last, 1), Decimal(exact.numerator) / Decimal(exact.denominator)
    )
