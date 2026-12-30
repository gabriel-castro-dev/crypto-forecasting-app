"""Schemas for the notices of the bell."""

import datetime as dt
from enum import StrEnum
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NoticeKey = Annotated[str, StringConstraints(pattern=r"^[a-z_]{1,40}:[a-z0-9@-]{1,120}$")]


class NoticeKind(StrEnum):
    ORDER_ANSWER = "order_answer"
    QUANTITY_DIFFERENCE = "quantity_difference"
    MATURITY = "maturity"
    PAYOUT_PAID = "payout_paid"
    PAYOUT_ANNOUNCED = "payout_announced"
    MATERIAL_FACT = "material_fact"
    OUT_OF_RANGE = "out_of_range"
    RISK_CHANGE = "risk_change"


class MoneyPart(BaseModel):
    money: float


class UnitsPart(BaseModel):
    units: float


class NoticeTargetOut(BaseModel):
    """Where the touch goes. ``symbol`` in ``asset`` and ``asset_news``; ``order_id`` in
    ``order``; ``orders``, ``payouts``, ``differences`` and ``fixed_income`` are lists."""

    screen: Literal[
        "asset",
        "asset_news",
        "order",
        "orders",
        "payouts",
        "differences",
        "fixed_income",
    ]
    symbol: Optional[str] = None
    order_id: Optional[str] = None


class NoticeOut(BaseModel):
    """One notice. ``detail`` is a sentence in pieces: amounts and units of the person come
    apart from the text, so that the screen can hide them. ``importance``: ``high`` asks
    something of the person, ``medium`` is about money or an official document, ``low`` is
    good to know."""

    key: str
    kind: NoticeKind
    importance: Literal["high", "medium", "low"]
    date: dt.date
    title: str
    detail: list[str | MoneyPart | UnitsPart]
    target: NoticeTargetOut
    is_read: bool


class NotificationsOut(BaseModel):
    """``items`` by importance and then by date. ``unread_count`` counts only them.

    ``omitted_count``: less important ones left out by the limit of each day.
    ``read_rule_changes``: keys of the rule changes already read, ``rule_change:<id>@<date>``.
    The approved texts live in the site, which adds them to this list.
    """

    items: list[NoticeOut]
    unread_count: int
    omitted_count: int
    read_rule_changes: list[str]


class ReadNoticesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    keys: list[NoticeKey] = Field(min_length=1, max_length=50)
