"""Risk and trend numbers of one asset, calculated from its daily bars."""

from enum import StrEnum


class VolatilityLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


def volatility_level(volatility_pct: float | None) -> VolatilityLevel | None:
    """Annual volatility in words (limits of Design.md §10)."""
    if volatility_pct is None:
        return None
    if volatility_pct < 25:
        return VolatilityLevel.LOW
    if volatility_pct <= 40:
        return VolatilityLevel.MEDIUM
    if volatility_pct <= 60:
        return VolatilityLevel.HIGH
    return VolatilityLevel.VERY_HIGH
