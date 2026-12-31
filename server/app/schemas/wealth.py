"""Schemas for the wealth of a person. Money in reais, percentages in points (11.8)."""

import datetime as dt
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.market_data.models import AssetClass
from app.portfolio.exposure import DependenceKind, When
from app.portfolio.off_exchange import IdleReason, OffExchangeClass
from app.schemas.portfolio import MonthOut, Period

WealthClass = AssetClass | OffExchangeClass


class WealthClassOut(BaseModel):
    """One class with something in it.

    ``value`` and ``items_count`` leave out what has no price. ``result`` compares only the
    items whose cost is known, and is ``null`` when none is. ``is_estimated``: some value
    was calculated from the rate, or is still the amount invested.
    """

    asset_class: WealthClass
    value: float
    weight_pct: float
    invested: float
    result: Optional[float] = None
    result_pct: Optional[float] = None
    items_count: int
    value_date: dt.date
    oldest_value_date: dt.date
    is_estimated: bool


class IncompleteItemOut(BaseModel):
    """An item that does not enter some number, and why.

    ``no_price``: held, but outside every amount; ``invested`` tells how much was paid.
    ``no_cost``: in ``total``, outside ``invested`` and ``result``.
    The others count by the amount invested. ``no_rate``: the person can tell the rate.
    ``no_index``: the rate is known, but not the index it follows. ``no_quota``: the fund has
    not published the quota of the application yet.
    """

    key: str
    name: str
    asset_class: WealthClass
    reason: Literal["no_price", "no_cost", "no_rate", "no_index", "no_quota"]
    invested: Optional[float] = None


class WealthMonthOut(BaseModel):
    """``previous_value + contributions + result = value``, to the cent.

    ``contributions`` is what was put in minus what was taken out. Positions informed without
    a purchase (``has_informed_positions``) enter it by the price of that day. ``income`` is
    the payouts received in the month: they went to the bank account, so they are outside
    the equation. ``earned`` is ``result + income``. ``contributions_total`` is everything put
    in minus taken out since the portfolio began, up to ``until``. ``is_partial``: the current
    month, up to ``until``.
    """

    exists: Literal[True] = True
    month: MonthOut
    until: dt.date
    is_partial: bool
    previous_value: float
    value: float
    contributions: float
    result: float
    income: float
    earned: float
    contributions_total: float
    has_informed_positions: bool
    is_estimated: bool


class MonthBeforeStartOut(BaseModel):
    """A month before the portfolio began. It has no amounts, which is not the same as zero."""

    exists: Literal[False] = False
    month: MonthOut
    until: dt.date


class DayItemOut(BaseModel):
    """What one asset made or lost in the session. ``change_pct`` is of its price."""

    symbol: str
    name: str
    asset_class: AssetClass
    change: float
    change_pct: Optional[float] = None


class DayChangeOut(BaseModel):
    """What moved the value in the last closed session, trades of the day discounted.

    Only what has a price on the exchange. The ``change`` of the items adds up to ``change``,
    to the cent. ``change_pct`` is over everything the person has, fixed income and funds
    included. ``without_close``: held, with an older price and no close of this session, so in
    no amount here.
    """

    session_date: dt.date
    previous_date: dt.date
    change: float
    change_pct: Optional[float] = None
    items: list[DayItemOut]
    without_close: list[str]


class CdiComparisonOut(BaseModel):
    """The same money, on the same days, at 100% of the CDI, before tax.

    What left the portfolio, payouts included, leaves the comparison on the same day.
    ``difference`` is ``earned`` of the year minus this ``earned``: negative when the CDI would
    have made more. ``until``: last day the CDI is known for.
    """

    earned: float
    difference: float
    until: dt.date


class WealthYearOut(BaseModel):
    """``previous_value + contributions + earned - income = value``, to the cent.

    ``earned`` includes ``income``, the payouts that went to the bank account, after tax.
    ``income_has_gross``: some of them has no known tax rule and is before tax.
    ``contributions`` is negative when more was taken out than put in. ``cdi`` is ``null``
    when it cannot be compared.
    """

    year: int
    start_date: dt.date = Field(description="31/12 anterior, ou o dia em que a carteira começou")
    first_month: MonthOut
    previous_value: float
    contributions: float
    earned: float
    income: float
    value: float
    income_has_gross: bool
    has_informed_positions: bool
    is_estimated: bool
    cdi: Optional[CdiComparisonOut] = None


class UpcomingOut(BaseModel):
    """Money on its way to the bank account.

    ``basis``: ``announced`` by the company or fund; ``estimated`` for the end of a paper, by
    its rate; ``current_value`` when the rate is unknown, and then ``amount`` is what the paper
    is worth today, not what will come. ``tax``: ``exempt``, ``deducted`` from ``amount`` or
    ``unknown``, and then ``amount`` is before tax. ``date`` is ``null`` for a payout without a
    day of payment.
    """

    key: str
    name: str
    asset_class: WealthClass
    kind: Literal["dividend", "jcp", "fii_income", "other", "maturity"]
    date: Optional[dt.date] = None
    amount: float
    basis: Literal["announced", "estimated", "current_value"]
    tax: Literal["exempt", "deducted", "unknown"]


class NotProjectedOut(BaseModel):
    """``no_forecast``: no range for this item. ``no_rate``: fixed income of unknown rate."""

    key: str
    name: str
    asset_class: WealthClass
    value: float
    reason: Literal["no_forecast", "no_rate"]


class WholeRangeOut(BaseModel):
    """The range on the scale of ``total``, for the chart: what has no projection stands still.
    Amounts are in whole reais, and percentages are over ``total``."""

    lower: float
    middle: float
    upper: float
    lower_pct: float
    middle_pct: float
    upper_pct: float


class ProjectionOut(BaseModel):
    """Probable range of what is held now, without new deposits. Never a promise.

    ``lower`` to ``upper`` should hold the result about ``confidence_pct`` times out of 100.
    They, ``middle`` and ``covered_value`` are only about the part that has a forecast:
    compare them with ``covered_value``, never with ``total``. The changes are from it.
    Amounts have three significant digits. ``represents_portfolio`` is ``false`` when less
    than half of the total is covered: do not show it as the range of the portfolio, and
    ``whole`` is ``null``.
    ``uses_historical_ranges``: some range is the past swing of the asset, not a model.
    """

    horizon_months: Literal[1, 3]
    horizon_sessions: int
    target_date: dt.date
    confidence_pct: int
    covered_value: float
    covered_pct: float
    represents_portfolio: bool
    lower: float
    middle: float
    upper: float
    lower_change: float
    middle_change: float
    upper_change: float
    lower_change_pct: float
    middle_change_pct: float
    upper_change_pct: float
    whole: Optional[WholeRangeOut] = None
    uses_historical_ranges: bool
    left_out: list[NotProjectedOut]


class WealthOut(BaseModel):
    """Everything in one real portfolio.

    ``unavailable_classes`` could not be read now, so they are in no amount: say so next to
    ``total``. ``result`` compares only items with a known cost. ``months`` is oldest first and
    has one entry for each month asked, even before ``started_on``.
    ``history_left_out`` lists assets held in these months that have no price at all.
    ``projections`` is empty when nothing held can be projected. ``day`` is ``null`` before two
    sessions with prices, and ``year`` in an empty portfolio. ``upcoming`` is by date, up to
    one year ahead, with what has no date at the end.
    """

    portfolio_id: str
    name: str
    total: float
    invested: float
    result: Optional[float] = None
    result_pct: Optional[float] = None
    value_date: Optional[dt.date] = Field(default=None, description="a mais recente")
    oldest_value_date: Optional[dt.date] = None
    classes: list[WealthClassOut]
    unavailable_classes: list[OffExchangeClass]
    incomplete: list[IncompleteItemOut]
    started_on: Optional[dt.date] = None
    months: list[WealthMonthOut | MonthBeforeStartOut]
    history_left_out: list[str]
    day: Optional[DayChangeOut] = None
    year: Optional[WealthYearOut] = None
    upcoming: list[UpcomingOut]
    projections: list[ProjectionOut]


class PeriodAccountOut(BaseModel):
    """``previous_value + contributions + earned - income = value``, to the cent."""

    previous_value: float
    contributions: float
    earned: float
    income: float
    value: float


class EarnedOut(BaseModel):
    """``earned_pct`` is over ``average_capital``: the money that was invested, on average, in
    the period. It is never a yearly rate, and is not the return the brokers show."""

    earned: float
    earned_pct: Optional[float] = None


class EarnedClassOut(EarnedOut):
    """``earned_pct`` is over the average of the class; ``null`` when all of it stopped."""

    asset_class: WealthClass


class EarnedPointOut(BaseModel):
    """Money earned since the start of the period, at the end of ``date``."""

    date: dt.date
    portfolio: float
    cdi: float
    ibov: Optional[float] = None


class ComparisonOut(BaseModel):
    """The same money, on the same days, in each place. Everything before income tax.

    ``covered_pct``: part of the portfolio in the comparison; the rest is in ``idle``.
    ``ibov`` is ``null`` when nothing was on the exchange in the period, or without the index.
    Points go from the start of the period to ``until``, at most 260.
    """

    covered_pct: float
    average_capital: Optional[float] = None
    portfolio: EarnedOut
    cdi: EarnedOut
    ibov: Optional[EarnedOut] = None
    points: list[EarnedPointOut]


class IdleOut(BaseModel):
    """Money whose value stopped on ``since``: it is in the account, not in the comparison.

    ``no_rate``: the person can tell the rate. ``no_index``: the paper follows an index that
    the app does not have. ``no_quota``: the fund never had a quota. ``old_value``: nothing
    newer than the value informed on ``since``.
    """

    key: str
    name: str
    asset_class: OffExchangeClass
    value: float
    since: dt.date
    reason: IdleReason


class WealthPerformanceOut(BaseModel):
    """What everything in the portfolio earned in a period, in reais.

    ``periods`` are the ones that change something: a new portfolio has only ``all``, and a
    longer ``period`` than the history is answered as ``all``. ``account`` is ``null`` in an
    empty portfolio. ``comparison`` is ``null`` with the reason: ``idle_money``, more than half
    of the portfolio stopped; ``short_history``, less than 20 sessions; ``no_prices``, most of
    it has no price; ``no_cdi``. Without a reason, there was no money in the period.
    ``tax_free_kinds`` are the kinds of paper compared that pay no income tax. ``left_out``:
    assets without any price.
    """

    portfolio_id: str
    period: Period
    periods: list[Period]
    start_date: Optional[dt.date] = Field(
        default=None, description="fim do dia anterior ao período, ou o dia em que começou"
    )
    until: dt.date
    account: Optional[PeriodAccountOut] = None
    classes: list[EarnedClassOut] = []
    comparison: Optional[ComparisonOut] = None
    no_comparison_reason: Optional[
        Literal["idle_money", "short_history", "no_prices", "no_cdi"]
    ] = None
    idle: list[IdleOut] = []
    tax_free_kinds: list[str] = []
    left_out: list[str]
    unavailable_classes: list[OffExchangeClass]
    has_informed_positions: bool = False
    income_has_gross: bool = False
    is_estimated: bool = False


class DependsOnOut(BaseModel):
    """Everything that depends on one bank, company, real estate fund or the government.

    ``papers`` has one entry for each paper or asset: a label such as ``CDB``, which may
    repeat, or a symbol. ``asset_class`` is the one of the largest of them.
    """

    name: str
    kind: DependenceKind
    asset_class: WealthClass
    value: float
    weight_pct: float
    papers: list[str]


class SpreadOut(BaseModel):
    """ETFs and funds: each one already gathers many papers."""

    value: float
    weight_pct: float
    names: list[str]


class TopSectorOut(BaseModel):
    """``exchange_weight_pct`` is over what is on the exchange, not over ``total``."""

    sector: str
    exchange_weight_pct: float


class DependenceOut(BaseModel):
    """``items`` is complete, the largest first. ``unknown_issuer``: papers whose bank the
    file did not tell. ``top_sector`` needs five assets on the exchange."""

    items: list[DependsOnOut]
    unknown_issuer: Optional[DependsOnOut] = None
    spread: Optional[SpreadOut] = None
    top_sector: Optional[TopSectorOut] = None


class PaperRefOut(BaseModel):
    """``label``: short name of the kind, such as ``CDB``. ``date``: day the paper ends."""

    name: str
    label: str
    date: Optional[dt.date] = None


class PartOut(BaseModel):
    value: float
    papers: list[PaperRefOut]


class NearLimitOut(BaseModel):
    """A bank with more than R$ 200 thousand. ``excess`` is what passes the limit, or zero."""

    name: str
    value: float
    excess: float
    has_value_at_cost: bool


class GuaranteeOut(BaseModel):
    """What happens if a bank breaks. ``limit`` is for each person in each bank, and
    ``ceiling`` for everything paid in four years, as read in the rules on ``checked_on``.

    Banks of the same group share the limit, and the app does not know which they are.
    ``has_value_at_cost``: part of ``covered`` counts by the amount invested, less than its
    worth. ``has_unknown_bank``: some covered paper has no known bank.
    """

    limit: float
    ceiling: float
    checked_on: dt.date
    covered: Optional[PartOut] = None
    government: Optional[PartOut] = None
    outside: Optional[PartOut] = None
    banks_count: int
    near_limit: list[NearLimitOut]
    is_above_ceiling: bool
    has_unknown_bank: bool
    has_value_at_cost: bool


class ReturnLineOut(BaseModel):
    """``now``: can be sold on any business day, by the price of the day. ``overdue``: ended
    and not redeemed. ``year``: ends in ``year``. ``later``: from ``year`` on. ``fund_rules``:
    each fund has its own. ``unknown``: no known end."""

    when: When
    year: Optional[int] = None
    value: float
    papers: list[PaperRefOut]


class NamedOut(BaseModel):
    name: str
    asset_class: WealthClass


class IbovDropOut(BaseModel):
    """What usually happens to the portfolio when the Ibovespa falls 10%, by the last twelve
    months of what is held today. ``change_pct`` is over ``total`` and may be positive.
    Fixed income stands still, and so does ``left_out``: less than 60 sessions of prices."""

    change: float
    change_pct: float
    left_out: list[NamedOut]


class MaxFallOut(BaseModel):
    """Largest fall of the real portfolio in twelve months, deposits discounted. ``change`` is
    the same fall over ``total``. ``to_recover_pct`` is zero when it already recovered."""

    change: float
    change_pct: float
    start_date: dt.date
    end_date: dt.date
    to_recover_pct: float


class MarketRiskOut(BaseModel):
    """``ibov_drop`` is ``null`` without enough prices. ``max_fall`` is ``null`` while
    ``sessions_missing`` is not zero, or when the portfolio never fell."""

    ibov_drop: Optional[IbovDropOut] = None
    max_fall: Optional[MaxFallOut] = None
    sessions_missing: int


class WealthRiskOut(BaseModel):
    """What everything in the portfolio depends on. ``schedule`` adds up to ``total``.
    ``guarantee`` is ``null`` without fixed income."""

    portfolio_id: str
    total: float
    dependence: DependenceOut
    guarantee: Optional[GuaranteeOut] = None
    schedule: list[ReturnLineOut]
    market: MarketRiskOut
    unavailable_classes: list[OffExchangeClass]
