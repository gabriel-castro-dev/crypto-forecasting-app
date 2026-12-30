"""Response schemas for current prices."""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel


class QuoteOut(BaseModel):
    """Current price of one B3 asset, in BRL.

    ``kind``: ``delayed`` is the last trade the source knows of, at ``traded_at``; ``close``
    is the close of ``trade_date`` and has no time. While the prices of the day are turned off
    in the server, every quote is the ``close`` of an earlier day. ``source`` is ``stored``
    when the close came from the database.
    ``change_pct`` is in points, against ``previous_close``. Both are ``null`` until the asset
    trades today, and in a ``close``.
    """

    symbol: str
    kind: Literal["delayed", "close"]
    price: float
    previous_close: Optional[float] = None
    change_pct: Optional[float] = None
    trade_date: date
    traded_at: Optional[datetime] = None
    source: str


class QuotesOut(BaseModel):
    """``delay_minutes`` is how late the source publishes a trade; ``null`` while the prices of
    the day are turned off, and then ``refresh_in_seconds`` waits for the next morning.

    ``refresh_in_seconds`` is how long until a new price may exist: asking before that gives
    the same answer. It is a wait, not an instant, because device clocks may be wrong.
    Assets that do not exist or never had a price are left out of ``quotes``.
    """

    market_open: bool
    delay_minutes: Optional[int] = None
    refresh_in_seconds: int
    quotes: list[QuoteOut]
