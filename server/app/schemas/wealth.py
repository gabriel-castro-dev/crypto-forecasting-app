"""Schemas for the wealth of a person. Money in reais, percentages in points (11.8)."""

import datetime as dt
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.market_data.models import AssetClass
from app.portfolio.off_exchange import OffExchangeClass
from app.schemas.portfolio import MonthOut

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
    ``no_rate``: counted by the amount invested, because its rate is unknown.
    """

    key: str
    name: str
    asset_class: WealthClass
    reason: Literal["no_price", "no_cost", "no_rate"]
    invested: Optional[float] = None


class WealthMonthOut(BaseModel):
    """``previous_value + contributions + result = value``, to the cent.

    ``contributions`` is what was put in minus what was taken out. Positions informed without
    a purchase (``has_informed_positions``) enter it by the price of that day. ``income`` is
    the payouts received in the month: they went to the bank account, so they are outside
    the equation. ``earned`` is ``result + income``, what the month yielded. ``is_partial``: the current month, up to ``until``.
    """

    month: MonthOut
    until: dt.date
    is_partial: bool
    previous_value: float
    value: float
    contributions: float
    result: float
    income: float
    earned: float
    has_informed_positions: bool
    is_estimated: bool


class WealthYearOut(BaseModel):
    """The current year, or since ``first_month`` when ``months`` begins after January.

    ``previous_value + contributions + earned - income = value``, to the cent: ``income`` was
    earned and left the portfolio for the bank account.
    """

    year: int
    first_month: MonthOut
    previous_value: float
    contributions: float
    earned: float
    income: float
    value: float


class NotProjectedOut(BaseModel):
    """``no_forecast``: no range for this item. ``no_rate``: fixed income of unknown rate."""

    key: str
    name: str
    asset_class: WealthClass
    value: float
    reason: Literal["no_forecast", "no_rate"]


class ProjectionOut(BaseModel):
    """Probable range of what is held now, without new deposits. Never a promise.

    ``lower`` to ``upper`` should hold the result about ``confidence_pct`` times out of 100.
    They, ``middle`` and ``covered_value`` are only about the part that has a forecast:
    compare them with ``covered_value``, never with ``total``. The changes are from it.
    Amounts have three significant digits. ``represents_portfolio`` is ``false`` when less
    than half of the total is covered: do not show it as the range of the portfolio.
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
    upper_change_pct: float
    uses_historical_ranges: bool
    left_out: list[NotProjectedOut]


class WealthOut(BaseModel):
    """Everything in one real portfolio.

    ``unavailable_classes`` could not be read now, so they are in no amount: say so next to
    ``total``. ``result`` compares only items with a known cost. ``months`` is oldest first.
    ``year`` adds up the ones of the current year; ``null`` when there is none.
    ``history_left_out`` lists assets held in these months that have no price at all.
    ``projections`` is empty when nothing held can be projected.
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
    months: list[WealthMonthOut]
    year: Optional[WealthYearOut] = None
    history_left_out: list[str]
    projections: list[ProjectionOut]
