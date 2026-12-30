"""Source-independent market-data records exchanged between providers and jobs."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum


class Market(StrEnum):
    B3 = "b3"
    CRYPTO = "crypto"


class AssetClass(StrEnum):
    STOCK = "stock"
    ETF = "etf"
    FII = "fii"
    BDR = "bdr"
    CRYPTO = "crypto"


class Benchmark(StrEnum):
    CDI = "CDI"
    IBOV = "IBOV"


class VolatilityLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class MarketDataError(Exception):
    """An external source refused, failed or answered something unusable."""


@dataclass(frozen=True, slots=True)
class ListedAsset:
    """An asset as listed by a catalog."""

    symbol: str
    name: str
    asset_class: AssetClass


@dataclass(frozen=True, slots=True)
class DailyBar:
    """One session. ``close`` is split-adjusted; ``adj_close`` also discounts payouts."""

    trade_date: date
    open: float
    high: float
    low: float
    close: float
    adj_close: float
    volume: int


@dataclass(frozen=True, slots=True)
class Split:
    """Each unit became ``ratio`` units: 2 in a 1-to-2 split, 0.1 in a 10-to-1 reverse split.

    Free shares also come as a split. ``ex_date`` is the first session in the new scale.
    """

    ex_date: date
    ratio: Decimal


@dataclass(frozen=True, slots=True)
class BenchmarkPoint:
    """CDI: percent per day. IBOV: closing points."""

    date: date
    value: float
