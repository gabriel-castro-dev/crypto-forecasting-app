"""Response schemas for assets of any market and for benchmarks."""

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict

from app.market_data.models import AssetClass, Market, VolatilityLevel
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
    """An asset with its most recent session (``null`` before the first load).

    ``change_pct`` is in points, against the previous session. ``volatility_level`` is
    ``null`` with less than 60 returns of history.
    """

    last_bar: Optional[DailyBarOut] = None
    change_pct: Optional[float] = None
    volatility_level: Optional[VolatilityLevel] = None


class IndicatorPointOut(_Row):
    """Chart lines of one session; ``null`` during warm-up."""

    trade_date: date
    sma_20: Optional[float] = None
    sma_50: Optional[float] = None
    sma_200: Optional[float] = None
    rsi_14: Optional[float] = None


class AssetIndicatorsOut(IndicatorPointOut):
    """Indicators at the last session, plus the chart lines in ``history``.

    ``*_pct`` fields are in points. ``max_drawdown_12m_pct`` is zero or negative.
    ``volume_ratio`` is the last volume over the 20-session average (``1.1`` = 1.1x).
    ``beta`` covers 12 months against ``beta_reference``: IBOV on B3, BTCUSDT in crypto.
    """

    trade_date: Optional[date] = None
    deviation_sma_200_pct: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    volatility_pct: Optional[float] = None
    volatility_level: Optional[VolatilityLevel] = None
    beta: Optional[float] = None
    beta_reference: str
    max_drawdown_12m_pct: Optional[float] = None
    volume_ratio: Optional[float] = None
    history: list[IndicatorPointOut]


class AssetListItemOut(_Row):
    """Last closed day of one asset.

    ``change_pct`` is in points (``1.12`` = 1.12%) and ``financial_volume`` in the market's
    currency (BRL or USDT). ``volatility_level`` is ``null`` with less than 60 sessions of
    history: low is under 25% a year, medium up to 40%, high up to 60%.
    """

    market: Market
    symbol: str
    name: str
    asset_class: AssetClass
    close: float
    change_pct: Optional[float] = None
    financial_volume: Optional[float] = None
    volatility_level: Optional[VolatilityLevel] = None
    trade_date: date


class AssetListOut(BaseModel):
    """One page of a list; ``total`` counts every asset in it."""

    total: int
    items: list[AssetListItemOut]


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
    of every kind and before tax, in shares of the last price: amounts from before a split
    are converted. ``events`` keeps each amount as it was announced.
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
