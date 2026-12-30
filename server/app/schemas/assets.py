"""Response schemas for assets of any market and for benchmarks."""

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict

from app.market_data.models import AssetClass, Market
from app.services.payout_tax import PayoutKind, TaxStatus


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
    """One cash payout per share or quota, in BRL.

    ``record_date`` (data-com) is the last day that gives right to it. ``status`` follows
    the calendar: ``paid`` from the payment date on, and ``announced`` before it or while
    ``payment_date`` is ``null``. ``net_per_unit`` is ``null`` when ``tax_status`` is
    ``unknown``. ``kind`` is ``other`` for amortization and while the source does not tell
    dividend from JCP.
    """

    kind: PayoutKind
    status: Literal["announced", "paid"]
    gross_per_unit: float
    net_per_unit: Optional[float] = None
    tax_status: TaxStatus
    record_date: date
    ex_date: Optional[date] = None
    payment_date: Optional[date] = None
    source: str


class AssetEventsOut(BaseModel):
    """Payouts of an asset.

    ``gross_per_unit_12m`` is what was paid per share or quota in the last twelve months,
    of every kind and before tax; amounts from before a split are not adjusted.
    ``yield_12m_pct`` divides it by the last close, and is ``null`` without a price.
    """

    gross_per_unit_12m: float
    yield_12m_pct: Optional[float] = None
    events: list[AssetEventOut]


class BenchmarkValueOut(_Row):
    """CDI in percent per day; IBOV in closing points."""

    date: date
    value: float
    source: str
