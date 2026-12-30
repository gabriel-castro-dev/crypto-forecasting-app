"""Schemas for orders and simulations. Money in the currency of the asset, percentages in
points (11.8)."""

import datetime as dt
from decimal import Decimal
from typing import Annotated, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.market_data.models import AssetClass, Market
from app.orders.models import ExecutorName, OrderState, OrderType, RejectReason, Side
from app.orders.rules import LotKind
from app.schemas.portfolio import SymbolIn

# Limites das colunas numeric do banco.
_Units = Annotated[Decimal, Field(gt=0, le=1_000_000_000, max_digits=18, decimal_places=8)]
_Price = Annotated[Decimal, Field(gt=0, le=1_000_000_000, max_digits=18, decimal_places=8)]
_Money = Annotated[Decimal, Field(ge=1, le=1_000_000_000, decimal_places=2)]


class _OrderFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    executor: ExecutorName
    market: Market = Market.B3
    symbol: SymbolIn
    side: Side
    order_type: OrderType = OrderType.MARKET
    limit_price: Optional[_Price] = None
    valid_until: Optional[dt.date] = Field(
        default=None, description="obrigatória na limitada; na outra, o servidor escolhe"
    )

    @model_validator(mode="after")
    def _check_limit(self) -> "_OrderFields":
        is_limit = self.order_type is OrderType.LIMIT
        if is_limit != (self.limit_price is not None):
            raise ValueError("limit_price goes with limit orders only")
        if is_limit != (self.valid_until is not None):
            raise ValueError("valid_until goes with limit orders only")
        if self.market is Market.CRYPTO and self.executor is not ExecutorName.SIMULATED:
            raise ValueError("crypto orders can only be simulated")
        return self


class OrderPreviewIn(_OrderFields):
    """Either ``quantity`` or ``amount``, the money to use, costs included."""

    quantity: Optional[_Units] = None
    amount: Optional[_Money] = None

    @model_validator(mode="after")
    def _check_size(self) -> "OrderPreviewIn":
        if (self.quantity is None) == (self.amount is None):
            raise ValueError("inform either quantity or amount")
        return self


class OrderIn(_OrderFields):
    """The order the person confirmed.

    ``idempotency_key`` is a UUID made when the summary opens. Send the same one when
    repeating after a failure: it never makes a second order.
    """

    idempotency_key: UUID
    quantity: _Units


class BrokerLotOut(BaseModel):
    symbol: str
    quantity: float


class OrderPreviewOut(BaseModel):
    """The summary to confirm.

    ``reference_price`` is the last known price, never the one of the execution, and is
    ``null`` for an asset without a recent price, which only accepts limit orders.
    ``estimated_costs`` and ``total`` use the limit when there is one.
    ``refusal`` is ready to show; while it is there, confirming answers 409 with the same text.
    ``executes_at`` and ``balance_after`` exist only in simulations. The weights are of the
    **real** portfolio, even in simulations, and are ``null`` without one.
    ``broker_lots`` has two items when the quantity needs two orders at the broker, and
    ``broker_symbol`` is the first; both are empty in crypto.
    """

    executor: ExecutorName
    market: Market
    symbol: str
    name: str
    currency: str
    side: Side
    order_type: OrderType
    quantity: float
    limit_price: Optional[float] = None
    valid_until: dt.date
    reference_price: Optional[float] = None
    reference_date: Optional[dt.date] = None
    reference_at: Optional[dt.datetime] = None
    cost_pct: float
    estimated_costs: float
    total: float
    available_quantity: Optional[float] = None
    executes_at: Optional[dt.datetime] = None
    balance_after: Optional[float] = None
    broker_symbol: Optional[str] = None
    lot_kind: Optional[LotKind] = None
    broker_lots: list[BrokerLotOut]
    weight_before_pct: Optional[float] = None
    weight_after_pct: Optional[float] = None
    refusal: Optional[str] = None


class OrderOut(BaseModel):
    """One order.

    ``total`` is what was executed, or the estimate while it was not. ``executes_at`` exists
    while a simulated order waits for its first session; a limit order may take longer.
    ``needs_answer``: ask whether the person executed it at the broker.
    ``cancel_requested``: a session may have used the order already, so the answer comes with
    the next prices. ``can_mark_executed`` stays true for an expired prepared order.
    """

    id: str
    executor: ExecutorName
    market: Market
    symbol: str
    name: str
    asset_class: Optional[AssetClass] = None
    currency: str
    side: Side
    order_type: OrderType
    quantity: float
    limit_price: Optional[float] = None
    valid_until: dt.date
    state: OrderState
    reject_reason: Optional[RejectReason] = None
    confirmed_at: dt.datetime
    executes_at: Optional[dt.datetime] = None
    reference_price: float
    estimated_costs: float
    total: float
    executed_quantity: Optional[float] = None
    executed_price: Optional[float] = None
    executed_costs: Optional[float] = None
    executed_on: Optional[dt.date] = None
    broker_symbol: Optional[str] = None
    lot_kind: Optional[LotKind] = None
    broker_lots: list[BrokerLotOut]
    needs_answer: bool
    can_cancel: bool
    can_mark_executed: bool
    cancel_requested: bool


class OrderEventOut(BaseModel):
    """A state the order reached, or ``cancel_requested`` or ``not_executed``."""

    event: str
    at: dt.datetime


class OrderDetailOut(OrderOut):
    """``events`` is the history, oldest first."""

    events: list[OrderEventOut]


class OrderExecutedIn(BaseModel):
    """What the broker's note says. ``costs`` is estimated when omitted.

    ``is_another_trade`` answers a 409 with ``code`` ``possible_duplicate``: the imported
    row is a different trade, and both must stay.
    """

    model_config = ConfigDict(extra="forbid")

    quantity: _Units
    price: _Price
    date: Optional[dt.date] = Field(default=None, description="hoje, quando omitida")
    costs: Optional[Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]] = None
    is_another_trade: Optional[bool] = None


class ExecutionRefusedOut(BaseModel):
    """``code`` and ``trade_date`` come only when an imported row looks like this trade.

    If it is the same, send again with ``trade_date`` as ``date``; if not, with
    ``is_another_trade``.
    """

    detail: str
    code: Optional[Literal["possible_duplicate"]] = None
    trade_date: Optional[dt.date] = None


class SimulationIn(BaseModel):
    """What is omitted keeps its value, or gets the default in the first time.

    ``initial_balance`` cannot change after the first simulated order. ``cost_pct`` is a
    percentage of each trade and applies to the executions from then on.
    """

    model_config = ConfigDict(extra="forbid")

    initial_balance: Optional[_Money] = None
    cost_pct: Optional[Annotated[Decimal, Field(ge=0, le=10, decimal_places=4)]] = None


class SimulatedPositionOut(BaseModel):
    symbol: str
    name: str
    asset_class: AssetClass
    quantity: float
    average_price: Optional[float] = None
    price: Optional[float] = None
    value: float
    result_pct: Optional[float] = None


class SimulationOut(BaseModel):
    """Fictitious money in one market. Never add it to the real portfolio.

    ``portfolio_id`` and ``start_date`` are ``null`` before the first order: the other values
    are the defaults it would start with. ``free_balance`` already discounts
    ``reserved_balance``, the purchases waiting for a price. ``invested_value`` is what the
    positions are worth now.
    """

    market: Market
    currency: Literal["BRL", "USDT"]
    portfolio_id: Optional[str] = None
    initial_balance: float
    cost_pct: float
    free_balance: float
    reserved_balance: float
    invested_value: float
    result_pct: float
    start_date: Optional[dt.date] = None
    positions: list[SimulatedPositionOut]
