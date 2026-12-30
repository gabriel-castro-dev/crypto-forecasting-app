"""Response schemas for assets of any market and for benchmarks."""

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict

from app.market_data.models import AssetClass, EventType, Market


class _Row(BaseModel):
    model_config = ConfigDict(extra="ignore")


class AssetOut(_Row):
    """One asset, identified by market and symbol.

    ``forecast_enabled`` tells whether the asset belongs to the universe that
    receives forecasts.
    """

    market: Market
    symbol: str
    name: str
    asset_class: AssetClass
    sector: Optional[str] = None
    isin: Optional[str] = None
    currency: str
    forecast_enabled: bool


class DailyBarOut(_Row):
    """One session. ``close`` is split-adjusted; ``adj_close`` also discounts payouts."""

    trade_date: date
    open: float
    high: float
    low: float
    close: float
    adj_close: float
    volume: float
    source: str


class AssetDetailOut(AssetOut):
    """An asset with its most recent session (``null`` before the first load)."""

    last_bar: Optional[DailyBarOut] = None


class AssetEventOut(_Row):
    """One cash payout per share or quota, gross, in BRL.

    ``record_date`` (data-com) is the last day that gives right to it. ``status`` follows
    the calendar: ``paid`` from the payment date on, and ``announced`` before it or while
    ``payment_date`` is ``null``. ``event_type`` is ``unspecified`` until the source tells
    dividend from JCP.
    """

    event_type: EventType
    status: Literal["announced", "paid"]
    amount: float
    record_date: date
    ex_date: Optional[date] = None
    payment_date: Optional[date] = None
    approved_on: Optional[date] = None
    source: str


class AssetEventsOut(BaseModel):
    """Payouts of an asset.

    ``paid_12m`` is the gross amount per share or quota paid in the last twelve months, of
    every type. Amounts from before a split are not adjusted.
    """

    paid_12m: float
    events: list[AssetEventOut]


class BenchmarkValueOut(_Row):
    """CDI in percent per day; IBOV in closing points."""

    date: date
    value: float
    source: str
