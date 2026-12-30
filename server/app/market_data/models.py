"""Source-independent market-data records exchanged between providers and jobs."""

from dataclasses import dataclass, field
from datetime import date, datetime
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


class EventType(StrEnum):
    """Kind of cash payout. ``UNSPECIFIED``: the source does not tell (CVM notices)."""

    DIVIDEND = "dividend"
    JCP = "jcp"
    INCOME = "income"
    AMORTIZATION = "amortization"
    CAPITAL_RETURN = "capital_return"
    UNSPECIFIED = "unspecified"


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
class ListedFund:
    """An investment fund in the registry. ``tax_rule`` is a ``FundTaxRule``."""

    cnpj: str
    name: str
    fund_class: str | None
    tax_rule: str


@dataclass(frozen=True, slots=True)
class FundQuote:
    """Value of one quota on ``day``. ``subclass`` is empty in funds without subclasses."""

    cnpj: str
    subclass: str
    day: date
    quota: Decimal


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
class LiveQuote:
    """Last trade a source knows of, which may be from an earlier session.

    Attributes:
        at: When the trade happened, not when it was read.
        previous_close: Close of the session before the one of ``at``; only reliable once
            the asset has traded today (sources reset it before the opening).
    """

    price: Decimal
    at: datetime
    previous_close: Decimal | None = None


@dataclass(frozen=True, slots=True)
class Split:
    """Each unit became ``ratio`` units: 2 in a 1-to-2 split, 0.1 in a 10-to-1 reverse split.

    Free shares also come as a split. ``ex_date`` is the first session in the new scale.
    """

    ex_date: date
    ratio: Decimal


class SplitKind(StrEnum):
    SPLIT = "split"
    REVERSE_SPLIT = "reverse_split"
    BONUS = "bonus"


@dataclass(frozen=True, slots=True)
class AnnouncedSplit:
    """A split as the exchange lists it; ``ex_date`` and ``ratio`` as in ``Split``.

    Attributes:
        kind: ``BONUS`` are free shares, which carry a cost; the other two do not.
    """

    kind: SplitKind
    ex_date: date
    ratio: Decimal
    isin: str | None = None
    symbol: str | None = None


@dataclass(frozen=True, slots=True)
class BenchmarkPoint:
    """CDI: percent per day. IBOV: closing points."""

    date: date
    value: float


@dataclass(frozen=True, slots=True)
class CorporateEvent:
    """One cash payout per share or quota, in BRL.

    Attributes:
        record_date: Data-com, the last day that gives right to the payout.
        ex_date: First session without that right (``None`` until computed).
        payment_date: ``None`` while the company has not set it.
        approved_on: Day of the corporate act; FII notices do not carry it.
        source_ref: Notice it came from. An amendment replaces everything that
            came from the notice it amends.
    """

    event_type: EventType
    amount: Decimal
    record_date: date
    payment_date: date | None
    source: str
    isin: str | None = None
    symbol: str | None = None
    approved_on: date | None = None
    source_ref: str | None = None
    ex_date: date | None = None


@dataclass(frozen=True, slots=True)
class Notice:
    """An announcement in its current version, with every payout it declares."""

    ref: str
    events: tuple[CorporateEvent, ...]


@dataclass(slots=True)
class NoticeBatch:
    """Notices read from one source.

    Attributes:
        withdrawn: Notices cancelled or replaced by another one.
        failed: Notices that could not be read; the next run tries them again.
    """

    notices: list[Notice] = field(default_factory=list)
    withdrawn: set[str] = field(default_factory=set)
    failed: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class AssetProfile:
    """Registry data of an asset; ``None`` is what the source does not inform."""

    isin: str | None = None
    sector: str | None = None
    cnpj: str | None = None
