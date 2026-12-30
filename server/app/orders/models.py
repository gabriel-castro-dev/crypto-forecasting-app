"""Records shared by the order rules."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from app.market_data.models import Market


class ExecutorName(StrEnum):
    """Who carries the order out. Real brokers join in phases 7 and 8."""

    SIMULATED = "simulated"
    PREPARED = "prepared"


class Side(StrEnum):
    BUY = "buy"
    SELL = "sell"


class OrderType(StrEnum):
    MARKET = "market"
    LIMIT = "limit"


class OrderState(StrEnum):
    """The allowed changes between states are in the database (``check_order_transition``)."""

    DRAFT = "draft"
    CONFIRMED = "confirmed"
    PENDING = "pending"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    HANDED_OFF = "handed_off"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"
    UNKNOWN = "unknown"


class RejectReason(StrEnum):
    INSUFFICIENT_BALANCE = "insufficient_balance"
    INSUFFICIENT_QUANTITY = "insufficient_quantity"
    SPLIT = "split"


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderDraft:
    """What the person asks for, before confirming."""

    market: Market
    asset: dict
    side: Side
    order_type: OrderType
    quantity: Decimal
    limit_price: Decimal | None
    valid_until: date


@dataclass(frozen=True, slots=True, kw_only=True)
class PendingOrder:
    """A simulated order waiting for a session.

    Attributes:
        cancel_requested_at: Sessions that open after it no longer count.
    """

    id: str
    asset_id: int
    symbol: str
    side: Side
    quantity: Decimal
    limit_price: Decimal | None
    valid_until: date
    confirmed_at: datetime
    cancel_requested_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class SessionBar:
    """Prices of one session, as traded on that day (splits undone)."""

    trade_date: date
    opens_at: datetime
    open: Decimal
    high: Decimal
    low: Decimal
