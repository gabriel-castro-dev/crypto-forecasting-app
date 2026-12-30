"""Schemas for the notices of the bell."""

import datetime as dt
from enum import StrEnum
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.wealth import WealthClass

NoticeKey = Annotated[str, StringConstraints(pattern=r"^[a-z_]{1,40}:[a-z0-9@-]{1,120}$")]


class NoticeKind(StrEnum):
    ORDER_ANSWER = "order_answer"
    QUANTITY_DIFFERENCE = "quantity_difference"
    MATURITY = "maturity"
    MISSING_RATE = "missing_rate"
    PAYOUT_PAID = "payout_paid"
    PAYOUT_ANNOUNCED = "payout_announced"
    MATERIAL_FACT = "material_fact"
    OUT_OF_RANGE = "out_of_range"
    RISK_CHANGE = "risk_change"
    NEWS = "news"


class MoneyPart(BaseModel):
    money: float


class UnitsPart(BaseModel):
    units: float


class NoticeTargetOut(BaseModel):
    """Where the touch goes. ``symbol`` in ``asset`` and
    ``asset_news``, and the code of the paper in the ``fixed_income`` of a ``maturity``; ``order_id`` in
    ``order``; ``orders``, ``payouts``, ``differences`` and ``fixed_income`` are lists;
    ``external`` opens ``url``, an https page of the newspaper. ``portfolio_id`` is ``null``
    when the notice is about more than one portfolio, or about none."""

    screen: Literal[
        "asset",
        "asset_news",
        "order",
        "orders",
        "payouts",
        "differences",
        "fixed_income",
        "external",
    ]
    symbol: Optional[str] = None
    order_id: Optional[str] = None
    portfolio_id: Optional[str] = None
    url: Optional[str] = None


class NoticeOut(BaseModel):
    """One notice. ``detail`` is a sentence in pieces: amounts and units of the person come
    apart from the text, so that the screen can hide them. ``importance``: ``high`` asks
    something of the person, ``medium`` is about money or an official document, ``low`` is
    good to know.

    The colored square: color of ``asset_class`` (neutral when ``null``: several classes, or the
    whole market), with the day of ``event_date`` in a ``maturity`` and ``label`` in the others.
    ``event_date`` is when the thing happens; ``date`` is when it became known. In ``news``,
    ``title`` is the headline as published by ``source_name``."""

    key: str
    kind: NoticeKind
    importance: Literal["high", "medium", "low"]
    date: dt.date
    event_date: Optional[dt.date] = None
    asset_class: Optional[WealthClass] = None
    symbol: Optional[str] = None
    label: str = Field(description="símbolo ou palavra curta, como Taxa, Juros e Bolsa")
    title: str
    detail: list[str | MoneyPart | UnitsPart]
    source_name: Optional[str] = None
    target: NoticeTargetOut
    is_read: bool


class NotificationsOut(BaseModel):
    """``items`` by importance and then by date. ``unread_count`` counts only them.

    ``see_now``: keys of up to 3 of the ``items`` that ask for something or have a day coming,
    in the order of the home screen. Reading them does not take them out.
    ``omitted_count``: less important ones left out by the limit of each day.
    ``read_rule_changes``: keys of the rule changes already read, ``rule_change:<id>@<date>``.
    The approved texts live in the site, which adds them to this list.
    """

    items: list[NoticeOut]
    see_now: list[str]
    unread_count: int
    omitted_count: int
    read_rule_changes: list[str]


class ReadNoticesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    keys: list[NoticeKey] = Field(min_length=1, max_length=50)
