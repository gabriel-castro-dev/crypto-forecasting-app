"""Schemas for the summary of the B3 session and the payouts announced by the market."""

import datetime as dt
from enum import StrEnum
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict

from app.market_data.models import AssetClass
from app.schemas.news import NewsItemOut
from app.schemas.wealth import DayChangeOut


class SessionStatus(StrEnum):
    """``complete``: ``numbers`` are of ``closed_session``. ``headlines_only``: its prices
    arrive in the next morning, and ``numbers``, when present, are of an earlier session."""

    COMPLETE = "complete"
    HEADLINES_ONLY = "headlines_only"


class TodayOut(BaseModel):
    """The B3 calendar for today, in Brasília. ``closed_reason`` is ready to be shown and is
    ``null`` in a session. ``next_opening`` is the next one that has not started yet."""

    date: dt.date
    has_session: bool
    closed_reason: Optional[str] = None
    next_opening: dt.datetime


class IndexOut(BaseModel):
    points: float
    change_pct: Optional[float] = None


class DollarOut(BaseModel):
    """Official rate of the Central Bank (PTAX, selling), in reais. It is published around
    13h and is not the last price of the market."""

    rate: float
    change_pct: Optional[float] = None


class MarketIndexesOut(BaseModel):
    """One line for the home screen. Hide it when ``session_date`` is not the day of the values
    shown. ``dollar`` is ``null`` when the Central Bank did not answer for the day."""

    session_date: dt.date
    ibovespa: IndexOut
    dollar: Optional[DollarOut] = None


class SessionMoverOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    symbol: str
    name: str
    asset_class: AssetClass
    close: float
    change_pct: float


class SessionNumbersOut(BaseModel):
    """``gainers`` and ``losers``: only assets with more than R$ 1 million traded in the day.
    ``dollar`` and ``ibovespa`` are ``null`` when their source did not answer for the day.

    ``portfolio`` is ``null`` without ``portfolio_id``, or when nothing in it has a price of
    this session. Its ``change_pct`` is over the exchange part only.
    """

    session_date: dt.date
    ibovespa: Optional[IndexOut] = None
    dollar: Optional[DollarOut] = None
    gainers: list[SessionMoverOut]
    losers: list[SessionMoverOut]
    portfolio: Optional[DayChangeOut] = None


class MarketSessionOut(BaseModel):
    """``closed_session`` is the last one that ended. ``headlines`` were published between its
    close and the end of that day; empty while no newspaper was read after it."""

    status: SessionStatus
    closed_session: dt.date
    today: TodayOut
    numbers: Optional[SessionNumbersOut] = None
    headlines: list[NewsItemOut]


class MarketPayoutOut(BaseModel):
    """A payout still to be paid, per share or quota, in BRL.

    ``gross_per_unit`` is before tax and ``net_per_unit`` after it, by the general rule: ``null``
    when there is no rule to work it out. ``record_date`` ("ter até") is the last day that gives
    right to it. ``announced_on`` is the day of the company's decision or, in funds, the day
    we learned of it. ``payment_date`` is ``null`` while the company did not set it.

    ``you_receive`` is for the whole position, after the tax that can be worked out;
    ``tax_status`` ``unknown`` means it is before tax. It is ``null`` when the person has no
    right to it, even if the asset ``is_held``.
    """

    symbol: str
    name: str
    asset_class: AssetClass
    kind: Literal["dividend", "jcp", "fii_income", "other"]
    gross_per_unit: float
    net_per_unit: Optional[float] = None
    record_date: dt.date
    payment_date: Optional[dt.date] = None
    announced_on: dt.date
    is_held: bool
    you_receive: Optional[float] = None
    tax_status: Literal["exempt", "estimated", "unknown"]


class MarketPayoutsOut(BaseModel):
    """One page, newest announcement first. ``total`` counts what the filters let through."""

    total: int
    items: list[MarketPayoutOut]
