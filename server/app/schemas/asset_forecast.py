"""Response schemas for asset forecasts, signals and the public scorecard."""

from datetime import date
from enum import StrEnum
from typing import Optional

from pydantic import BaseModel

from app.market_data.models import Market


class PriceRangeOut(BaseModel):
    """Range that should hold the price 8 times out of 10, payouts included.

    ``is_fallback`` means no model passed the gate: this is the historical range
    of the asset, not a model forecast.
    """

    low: float
    middle: float
    high: float
    low_return: float
    middle_return: float
    high_return: float
    model: str
    is_fallback: bool


class RiskLevel(StrEnum):
    """Third of the followed assets, on the same date, where this one falls."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class VolatilityOut(BaseModel):
    """Annualized volatility: expected in the horizon and usual in the last 252 sessions."""

    expected: float
    usual: float
    level: RiskLevel
    percentile: int
    model: str
    is_fallback: bool


class RelativeStrengthOut(BaseModel):
    """Position among the followed assets: 100 is the strongest against the Ibovespa."""

    percentile: int
    model: str


class HorizonForecastOut(BaseModel):
    """``relative_strength`` is ``null`` while no model passes the gate."""

    horizon_sessions: int
    target_date: date
    range: PriceRangeOut
    volatility: VolatilityOut
    relative_strength: Optional[RelativeStrengthOut] = None


class AssetForecastOut(BaseModel):
    """Most recent forecast of one asset, made from the close of ``origin_date``."""

    market: Market
    symbol: str
    origin_date: date
    origin_close: float
    model_version: str
    horizons: list[HorizonForecastOut]


class SignalKind(StrEnum):
    BELOW_RANGE = "below_range"
    ABOVE_RANGE = "above_range"
    STRONGER = "stronger_than_ibovespa"
    WEAKER = "weaker_than_ibovespa"
    RISK_UP = "risk_up"
    RISK_DOWN = "risk_down"


class SignalOut(BaseModel):
    """An observable fact about an asset. It never says what to do."""

    kind: SignalKind
    reason: str
    date: date
    horizon_sessions: int
    is_fallback: bool


class ScorecardOut(BaseModel):
    """How often the published range held the outcome.

    ``hit_rate`` is ``null`` while there are too few distinct sessions: show the
    counts instead of a percentage.
    """

    market: Market
    horizon_sessions: int
    is_fallback: bool
    evaluated: int
    hits: int
    origin_dates: int
    first_origin: date
    last_origin: date
    expected_rate: float
    hit_rate: Optional[float] = None
