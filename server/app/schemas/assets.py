"""Response schemas for assets of any market and for benchmarks."""

from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.market_data.models import AssetClass, Market
from app.services.asset_indicators import VolatilityLevel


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


class BenchmarkValueOut(_Row):
    """CDI in percent per day; IBOV in closing points."""

    date: date
    value: float
    source: str
