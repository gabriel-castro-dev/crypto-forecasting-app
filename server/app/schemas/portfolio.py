"""Schemas for portfolios. Money in the currency of the asset, percentages in points (11.8)."""

import datetime as dt
from decimal import Decimal
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.market_data.models import AssetClass, Market
from app.schemas.asset_forecast import SignalOut

PortfolioKind = Literal["real", "simulated"]
Period = Literal["6m", "ytd", "12m", "all"]
SymbolIn = Annotated[
    str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9]{1,20}$")
]
# Limites das colunas numeric do banco.
_Units = Annotated[Decimal, Field(max_digits=20, decimal_places=8)]
_Price = Annotated[Decimal, Field(ge=0, max_digits=20, decimal_places=8)]
_Costs = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]


class PortfolioIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)] = (
        "Minha carteira"
    )
    kind: Literal["real"] = "real"


class PortfolioOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    kind: PortfolioKind
    created_at: dt.datetime


class TransactionIn(BaseModel):
    """An entry typed by the person.

    ``initial_position`` means "I hold this many today": ``price`` is the average paid, and
    may be left out; it replaces what earlier entries add up to. In ``split``, ``quantity``
    is how many units were credited; in ``reverse_split``, the total after it. Only an
    ``adjustment`` accepts a negative quantity.
    """

    model_config = ConfigDict(extra="forbid")

    market: Market = Market.B3
    symbol: SymbolIn
    kind: Literal[
        "buy", "sell", "initial_position", "adjustment", "split", "reverse_split", "bonus"
    ]
    quantity: _Units
    price: Optional[_Price] = None
    costs: _Costs = Decimal(0)
    trade_date: Optional[dt.date] = Field(
        default=None, ge=dt.date(1990, 1, 1), description="hoje, quando omitida"
    )

    @model_validator(mode="after")
    def _check(self) -> "TransactionIn":
        if self.quantity == 0 or (self.quantity < 0 and self.kind != "adjustment"):
            raise ValueError("quantity must be positive")
        if self.kind in ("buy", "sell") and self.price is None:
            raise ValueError("price is required to buy or sell")
        return self


class TransactionOut(BaseModel):
    """``symbol`` is ``null`` while the code from the file is not recognized."""

    id: str
    market: Optional[Market] = None
    symbol: Optional[str] = None
    name: Optional[str] = None
    source_symbol: Optional[str] = None
    kind: str
    trade_date: dt.date
    quantity: float
    price: Optional[float] = None
    costs: float
    amount: Optional[float] = None
    source: Literal["manual", "b3_movements", "b3_position", "order", "simulation"]


class UnrecognizedOut(BaseModel):
    source_symbol: str
    quantity: float
    first_date: dt.date
    suggested_symbol: Optional[str] = None


class DifferenceOut(BaseModel):
    """``reported_quantity`` is what B3 informed on ``reported_date``."""

    symbol: str
    name: str
    computed_quantity: float
    reported_quantity: float
    reported_date: dt.date


class OpenIssuesOut(BaseModel):
    unrecognized: list[UnrecognizedOut]
    differences: list[DifferenceOut]


class PositionOut(BaseModel):
    """One asset held.

    ``price`` and what depends on it are ``null`` until the asset has a collected price,
    usually the morning after it enters the portfolio. ``average_price`` and ``result_pct``
    are ``null`` when part of the units came without a price. ``has_missing_history`` tells
    that some sale was larger than the purchases known.
    """

    market: Market
    symbol: str
    name: str
    asset_class: AssetClass
    quantity: float
    average_price: Optional[float] = None
    invested: Optional[float] = None
    price: Optional[float] = None
    price_date: Optional[dt.date] = None
    value: Optional[float] = None
    weight_pct: Optional[float] = None
    day_change_pct: Optional[float] = None
    day_contribution: Optional[float] = None
    result: Optional[float] = None
    result_pct: Optional[float] = None
    has_missing_history: bool = False


class YearOut(BaseModel):
    """Current year, or since ``start_date`` when the portfolio is newer than that."""

    start_date: dt.date
    return_pct: float
    cdi_pct: float
    ibov_pct: Optional[float] = None


class SummaryOut(BaseModel):
    """``total`` leaves out the positions without a price, counted in ``unpriced_count``."""

    total: float
    invested: float
    day_change: Optional[float] = None
    day_change_pct: Optional[float] = None
    session_date: Optional[dt.date] = None
    last_transaction_date: Optional[dt.date] = None
    unpriced_count: int
    positions: list[PositionOut]
    year: Optional[YearOut] = None
    open_issues: OpenIssuesOut


class PerformancePointOut(BaseModel):
    """Accumulated percentages since the first point."""

    date: dt.date
    portfolio_pct: float
    cdi_pct: float
    ibov_pct: Optional[float] = None


class PerformanceOut(BaseModel):
    """Time-weighted return, so deposits and withdrawals do not change the comparison.

    ``points`` starts at zero and is empty while no session closed after ``start_date``.
    ``from_position_only`` tells that nothing older than the B3 position is known.

    The amounts cover the whole life of the portfolio, whatever the period:
    ``total_result = market_value - invested + realized_result + income_received``.
    Positions without a price or without a known cost stay out of ``market_value`` and
    ``invested``, and are listed in ``left_out``.
    """

    period: Period
    start_date: Optional[dt.date] = None
    from_position_only: bool
    points: list[PerformancePointOut]
    invested: float
    market_value: float
    realized_result: float
    income_received: float
    total_result: float
    left_out: list[str]


class IncomeOut(BaseModel):
    """One payout, for the whole position.

    ``net_amount`` is ``null`` when ``tax_status`` is ``unknown``. ``reported`` is the
    amount B3 informed in the file, already after tax.
    """

    symbol: str
    name: str
    kind: Literal["dividend", "jcp", "fii_income", "other"]
    status: Literal["announced", "paid"]
    quantity: float
    gross_amount: float
    net_amount: Optional[float] = None
    tax_status: Literal["exempt", "estimated", "unknown", "reported"]
    record_date: Optional[dt.date] = None
    payment_date: Optional[dt.date] = None


class IncomeTotalOut(BaseModel):
    """``amount`` is after tax, except for payouts of unknown tax, which enter in full."""

    amount: float
    has_unknown_tax: bool


class IncomeMonthOut(IncomeTotalOut):
    month: Annotated[str, Field(pattern=r"^\d{4}-\d{2}$", examples=["2026-03"])]


class PortfolioIncomeOut(BaseModel):
    """``has_announcements`` is ``false`` while payout announcements are unavailable: then
    only what came in the imported files is listed."""

    has_announcements: bool
    upcoming_30d: IncomeTotalOut
    upcoming_30d_until: dt.date
    upcoming: list[IncomeOut]
    received: list[IncomeOut]
    received_by_month: list[IncomeMonthOut]


class PortfolioSignalOut(SignalOut):
    """A signal of an asset the person holds. ``is_new``: the previous session did not have
    it, for the same asset, kind and horizon."""

    symbol: str
    name: str
    is_new: bool


class TopPositionOut(BaseModel):
    symbol: str
    weight_pct: float


class WeightOut(BaseModel):
    """``sector`` is ``null`` for assets without one: group them by ``asset_class``."""

    sector: Optional[str] = None
    asset_class: Optional[AssetClass] = None
    weight_pct: float


class DrawdownOut(BaseModel):
    """Largest fall in 12 months. ``to_recover_pct`` is zero when it was recovered."""

    max_drawdown_pct: float
    start_date: dt.date
    end_date: dt.date
    to_recover_pct: float


class RiskOut(BaseModel):
    """Concentration and usual movement of what is held now.

    ``daily_move`` and ``drop_if_ibov_minus_10_pct`` apply today's weights to the prices of
    the last 12 months, and need 60 sessions. ``drawdown`` is of the real portfolio.
    """

    positions_count: int
    top_position: Optional[TopPositionOut] = None
    top3_weight_pct: Optional[float] = None
    equal_weight_pct: Optional[float] = None
    sector_weights: list[WeightOut]
    class_weights: list[WeightOut]
    daily_move_pct: Optional[float] = None
    daily_move_amount: Optional[float] = None
    drop_if_ibov_minus_10_pct: Optional[float] = None
    drawdown: Optional[DrawdownOut] = None


class ResolutionIn(BaseModel):
    """Which asset a code of the file is now, or ``later`` to be asked again."""

    model_config = ConfigDict(extra="forbid")

    source_symbol: SymbolIn
    symbol: Optional[SymbolIn] = None
    later: bool = False

    @model_validator(mode="after")
    def _check(self) -> "ResolutionIn":
        if self.later == (self.symbol is not None):
            raise ValueError("inform either symbol or later")
        return self


class ResolvedOut(BaseModel):
    transactions: int


class ImportRowErrorOut(BaseModel):
    row: int
    reason: str


class ImportFileOut(BaseModel):
    """``error`` explains why the whole file was refused; ``rejected`` lists single rows."""

    file_name: str
    report_type: Optional[Literal["movements", "position"]] = None
    error: Optional[str] = None
    ignored: int = 0
    rejected: list[ImportRowErrorOut] = []


class ImportLineOut(BaseModel):
    trade_date: dt.date
    kind: str
    symbol: str
    quantity: float
    price: Optional[float] = None
    amount: Optional[float] = None


class ImportPreviewOut(BaseModel):
    """``new`` counts known assets only; ``unrecognized`` counts the rows that wait."""

    files: list[ImportFileOut]
    new: int
    existing: int
    unrecognized: int
    lines: list[ImportLineOut]
    unrecognized_symbols: list[UnrecognizedOut]


class ImportResultOut(BaseModel):
    """``batch_id`` undoes the import, and is ``null`` when there was nothing to write."""

    batch_id: Optional[str] = None
    imported: int
    existing: int
    unrecognized: int
    rejected: int


class ImportBatchOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    reports: list[Literal["movements", "position"]]
    accepted: int
    rejected: int
    snapshot_date: Optional[dt.date] = None
    created_at: dt.datetime


class AccountOut(BaseModel):
    """What would be deleted with the account."""

    email: Optional[str] = None
    assets_count: int
    transactions_count: int
    orders_count: int = 0
