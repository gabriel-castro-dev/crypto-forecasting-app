"""Response schemas for asset forecasts, signals and the public scorecard.

Fields follow section 13 of ``docs/design/Design.md`` (v4).
"""

from datetime import date
from enum import StrEnum
from typing import Optional

from pydantic import BaseModel, Field

from app.market_data.models import Market


class RiskLevel(StrEnum):
    """Third of the followed assets, on the same date, where this one falls."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AssetForecastOut(BaseModel):
    """Forecast of one horizon, made from the close of ``reference_date``.

    ``lower`` to ``upper`` should hold the price 8 times out of 10, counting payouts
    received in the period. ``is_fallback`` means no model passed the gate: it is then
    the historical range of the asset, not a model forecast.

    ``volatility`` is annualized and has its own ``volatility_is_fallback``.
    ``relative_percentile`` (100 = strongest against the Ibovespa) is ``null`` while no
    model passes the gate.
    """

    horizon_sessions: int
    reference_price: float
    reference_date: date
    target_date: date
    lower: float
    median: float
    upper: float
    is_fallback: bool
    volatility: float
    usual_volatility: float
    volatility_level: RiskLevel
    volatility_is_fallback: bool
    relative_percentile: Optional[int] = None
    model_version: str


class SignalKind(StrEnum):
    BELOW_RANGE = "below_range"
    ABOVE_RANGE = "above_range"
    STRONGER = "stronger_than_ibovespa"
    WEAKER = "weaker_than_ibovespa"
    RISK_UP = "risk_up"
    RISK_DOWN = "risk_down"


class SignalOut(BaseModel):
    """An observable fact about an asset. It never says what to do.

    ``reason_values`` brings the numbers that explain it, by ``kind``:

    - range: ``lower``, ``upper``, ``reference_price``, ``price``;
    - risk: ``volatility``, ``usual_volatility``;
    - strength: ``relative_percentile``.
    """

    kind: SignalKind
    reason_values: dict[str, float]
    date: date
    horizon_sessions: int
    is_fallback: bool


class HitsOut(BaseModel):
    """How often the published range held the price. The promise is ``expected_rate``.

    ``historical`` counts, within ``total``, the ranges that were historical.
    ``sessions`` counts distinct dates: assets of the same day move together, so the
    percentage only means something when ``is_conclusive``.
    """

    hits: int
    total: int
    historical: int
    sessions: int
    is_conclusive: bool
    from_: Optional[date] = Field(alias="from", default=None)
    to: Optional[date] = None

    model_config = {"populate_by_name": True}


class HorizonHitsOut(HitsOut):
    horizon_sessions: int


class EndedForecastOut(BaseModel):
    """``final_price`` includes payouts of the period, to compare with the range."""

    symbol: str
    horizon_sessions: int
    reference_date: date
    target_date: date
    lower: float
    upper: float
    final_price: float
    hit: bool
    is_fallback: bool


class ScorecardOut(HitsOut):
    market: Market
    expected_rate: float
    horizons: list[HorizonHitsOut]
    latest: list[EndedForecastOut]
