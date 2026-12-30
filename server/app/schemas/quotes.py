"""Response schemas for current prices."""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel


class QuoteOut(BaseModel):
    """Current price of one B3 asset, in BRL.

    ``kind``: ``delayed`` is the last trade the source knows of, at ``traded_at``; ``close``
    is the last stored close, used when the source did not answer, and has no time.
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
    """``delay_minutes`` is how late the source publishes a trade.

    ``refresh_at`` is when a new price may exist: asking before it gives the same answer.
    Assets that do not exist or never had a price are left out of ``quotes``.
    """

    market_open: bool
    delay_minutes: int
    refresh_at: datetime
    quotes: list[QuoteOut]
