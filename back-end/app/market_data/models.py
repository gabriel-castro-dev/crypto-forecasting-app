"""Source-independent market-data records exchanged between providers and jobs."""

from dataclasses import dataclass
from datetime import date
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


class MarketDataError(Exception):
    """An external source refused, failed or answered something unusable."""


@dataclass(frozen=True, slots=True)
class ListedAsset:
    """An asset as listed by a catalog, with the money traded on the last session."""

    symbol: str
    name: str
    asset_class: AssetClass
    traded_value: float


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
class BenchmarkPoint:
    """CDI: percent per day. IBOV: closing points."""

    date: date
    value: float
