"""Schemas for portfolios. Money in the currency of the asset, percentages in points (11.8)."""

import datetime as dt
from decimal import Decimal
from typing import Annotated, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.market_data.models import AssetClass, Market, SplitKind
from app.portfolio.sales_tax import LeftOut, SalesWarning, TaxGroup
from app.schemas.asset_forecast import SignalOut
from app.schemas.funds import ImportFundOut

PortfolioKind = Literal["real", "simulated"]
Period = Literal["6m", "ytd", "12m", "all"]
SymbolIn = Annotated[
    str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9]{1,20}$")
]
# Limites das colunas numeric do banco.
_Units = Annotated[Decimal, Field(max_digits=20, decimal_places=8)]
_Price = Annotated[Decimal, Field(ge=0, max_digits=20, decimal_places=8)]
_Costs = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]


PortfolioName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)
]


class PortfolioIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PortfolioName = "Minha carteira"
    kind: Literal["real"] = "real"


class PortfolioRenameIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PortfolioName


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


class NewTransactionIn(TransactionIn):
    """Sending the same ``idempotency_key`` again gives back the entry already stored.

    With other data it is refused with 409: a corrected entry needs a new key. The key is
    unique in the portfolio.
    """

    idempotency_key: Optional[UUID] = None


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


MonthOut = Annotated[str, Field(pattern=r"^\d{4}-\d{2}$", examples=["2026-03"])]


class SalesDeadlineOut(BaseModel):
    """A closed month had a gain with sales, and the payment deadline has not passed."""

    month: MonthOut
    deadline: dt.date


class MissingSplitOut(BaseModel):
    """The asset had a split, reverse split or bonus that is not in the portfolio.

    ``ex_date`` is the first session with the new quantity. ``ratio`` is what each unit
    became: 2, or 0.1. To enter it, send a transaction with this ``kind``, ``ex_date`` as
    ``trade_date`` and ``entry_quantity`` as ``quantity``. When ``entry_quantity`` is zero,
    a reverse split left no whole unit: the entry is an ``adjustment`` that zeroes the asset.
    """

    symbol: str
    name: str
    kind: SplitKind
    ex_date: dt.date
    ratio: float
    quantity_before: float
    quantity_after: float
    entry_quantity: float


class OpenIssuesOut(BaseModel):
    """``missing_splits`` has at most one per asset, the oldest: the next depends on it."""

    unrecognized: list[UnrecognizedOut]
    differences: list[DifferenceOut]
    missing_splits: list[MissingSplitOut] = []
    sales_deadline: Optional[SalesDeadlineOut] = None


class PositionOut(BaseModel):
    """One asset held.

    ``price`` is the close of ``price_date``, read from the source when the asset is not in
    the database yet, usually until the morning after it enters the portfolio; it is ``null``
    only when the source fails too. ``price_at`` has the time of a price of the day, and only
    exists while the server is configured to show those. ``average_price`` and ``result_pct``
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
    price_at: Optional[dt.datetime] = None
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
    """``total`` leaves out the positions without a price, counted in ``unpriced_count``.

    ``year`` is ``null`` while ``awaiting_prices`` lists what is missing from it: assets held
    whose closes were not collected yet and that are a relevant part of the portfolio.

    ``has_sales`` tells that ``/sales-tax`` has something to show; always ``false`` in a
    simulated portfolio.
    """

    total: float
    invested: float
    day_change: Optional[float] = None
    day_change_pct: Optional[float] = None
    session_date: Optional[dt.date] = None
    last_transaction_date: Optional[dt.date] = None
    unpriced_count: int
    positions: list[PositionOut]
    year: Optional[YearOut] = None
    awaiting_prices: list[str]
    has_sales: bool
    open_issues: OpenIssuesOut


class PerformancePointOut(BaseModel):
    """Accumulated percentages since the first point."""

    date: dt.date
    portfolio_pct: float
    cdi_pct: float
    ibov_pct: Optional[float] = None


class PerformanceOut(BaseModel):
    """Time-weighted return, so deposits and withdrawals do not change the comparison.

    ``points`` starts at zero and is empty while no session closed after ``start_date``, or
    while ``awaiting_prices`` is not empty (see ``SummaryOut``).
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
    awaiting_prices: list[str]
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
    month: MonthOut


class PortfolioIncomeOut(BaseModel):
    """``has_announcements`` is ``false`` while payout announcements are unavailable: then
    only what came in the imported files is listed."""

    has_announcements: bool
    upcoming_30d: IncomeTotalOut
    upcoming_30d_until: dt.date
    upcoming: list[IncomeOut]
    received: list[IncomeOut]
    received_by_month: list[IncomeMonthOut]


class SalesGroupOut(BaseModel):
    """Assets whose losses offset each other: ``common`` is stocks, ETFs and BDRs.

    ``sales`` and the counts cover every sale of the group. ``result`` leaves out the sales
    of ``not_calculated`` and the ``gain_within_limit`` of the month, and is ``null`` when
    nothing is left. ``gain_after_losses`` is not the tax. ``loss_balance`` is the loss to
    offset at the end of the month.
    """

    group: TaxGroup
    sales: float
    sales_count: int
    calculated_count: int
    result: Optional[float] = None
    losses_used: float
    gain_after_losses: float
    loss_balance: float


class SaleNotCalculatedOut(BaseModel):
    """A sale without a result. It counts as sold, except for ``unknown_asset``, whose type
    is not known. ``unit``: no official source tells if the stock limit covers units."""

    symbol: str
    trade_date: dt.date
    amount: float
    reason: LeftOut


class SalesMonthOut(BaseModel):
    """One month, with or without sales; ``groups`` always has both.

    ``stock_result`` is ``null`` when no stock sale could be calculated.
    ``gain_within_limit`` is the part of it under the limit rule, which enters no group.
    ``is_complete`` is ``false`` when ``not_calculated`` has something.
    """

    month: MonthOut
    is_closed: bool
    stock_sales: float
    stock_sales_count: int
    stock_calculated_count: int
    stock_result: Optional[float] = None
    is_within_limit: bool
    gain_within_limit: float
    groups: list[SalesGroupOut]
    payment_deadline: Optional[dt.date] = None
    not_calculated: list[SaleNotCalculatedOut]
    warnings: list[SalesWarning]
    is_complete: bool


class SalesReminderOut(SalesDeadlineOut):
    """``groups`` had a gain after losses. ``has_gain_above_limit``: stocks passed the limit
    and had a gain; otherwise the gain of ``common`` came from ETFs or BDRs."""

    groups: list[TaxGroup]
    has_gain_above_limit: bool


class SalesTaxOut(BaseModel):
    """Sales of a year, month by month. It never tells the tax to pay.

    ``months`` goes from the first transaction to the current month, oldest first.
    ``reminder`` does not depend on the year asked. ``is_complete`` is ``false`` when, in
    any year, a sale was left out or a warning may change a result: losses are carried
    from one year to the next.
    """

    as_of: dt.date
    year: int
    first_transaction_date: Optional[dt.date] = None
    stock_sales_limit: float
    months: list[SalesMonthOut]
    years_with_sales: list[int]
    reminder: Optional[SalesReminderOut] = None
    warnings: list[SalesWarning | Literal["other_portfolios"]]
    is_complete: bool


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


class ImportLeftOutOut(BaseModel):
    """Rows left out on purpose, by reason. ``rows`` has the first ones."""

    reason: str
    count: int
    rows: list[int]


class ImportFileOut(BaseModel):
    """``error`` explains why the whole file was refused; ``rejected`` lists single rows.

    ``ignored`` is the total of ``left_out``.
    """

    file_name: str
    report_type: Optional[Literal["movements", "position", "funds"]] = None
    error: Optional[str] = None
    ignored: int = 0
    left_out: list[ImportLeftOutOut] = []
    rejected: list[ImportRowErrorOut] = []


class ImportLineOut(BaseModel):
    """``possible_duplicate_of`` is the date of an order marked as executed that may be this
    same trade. If it is, correct the date of that entry before importing.
    """

    trade_date: dt.date
    kind: str
    symbol: str
    quantity: float
    price: Optional[float] = None
    amount: Optional[float] = None
    possible_duplicate_of: Optional[dt.date] = None


class ImportPaperLineOut(BaseModel):
    """A movement of fixed income. ``amount`` is ``null`` when B3 does not tell the cost."""

    movement_date: dt.date
    kind: Literal["application", "opening", "redemption", "sale", "interest"]
    code: str
    name: str
    amount: Optional[float] = None


class ImportFixedIncomeOut(BaseModel):
    """``reported`` counts the papers whose current value came in Posição."""

    new: int
    existing: int
    reported: int
    lines: list[ImportPaperLineOut]


class ImportPreviewOut(BaseModel):
    """``new`` counts known assets only; ``unrecognized`` counts the rows that wait.

    These counts and ``lines`` are of the exchange; ``fixed_income`` and ``funds`` have their
    own. ``fixed_income`` is ``null`` while the app cannot store it, and its rows come in
    ``left_out``. ``funds`` has what came in the fund statements.
    """

    files: list[ImportFileOut]
    new: int
    existing: int
    unrecognized: int
    lines: list[ImportLineOut]
    unrecognized_symbols: list[UnrecognizedOut]
    fixed_income: Optional[ImportFixedIncomeOut] = None
    funds: list[ImportFundOut] = []


class ImportResultOut(BaseModel):
    """``batch_id`` undoes the import, funds included, and is ``null`` when there was nothing
    to write. ``fund_movements`` is not part of ``imported``."""

    batch_id: Optional[str] = None
    imported: int
    fixed_income_imported: int = 0
    existing: int
    unrecognized: int
    rejected: int
    fund_movements: int = 0


class ImportBatchOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    reports: list[Literal["movements", "position", "funds"]]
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
    fixed_income_count: int = 0
    fund_movements_count: int = 0
