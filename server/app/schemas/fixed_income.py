"""Schemas for fixed income. Money in reais, percentages in points (102 is 102% of the CDI)."""

import datetime as dt
from decimal import Decimal
from typing import Annotated, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.portfolio.fixed_income import CostReason, Indexer, PaperKind, RateSource
from app.portfolio.off_exchange import ValueBasis

Liquidity = Literal["daily", "at_maturity"]
_Day = Annotated[dt.date, Field(ge=dt.date(1990, 1, 1), le=dt.date(2100, 12, 31))]
_Amount = Annotated[Decimal, Field(gt=0, lt=Decimal("1e11"), decimal_places=2)]
_Quantity = Annotated[Decimal, Field(gt=0, lt=Decimal("1e11"), decimal_places=8)]
_Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
_MIN_CDI_PERCENT = 20


class PaperTermsIn(BaseModel):
    """What the person knows about a paper.

    ``rate`` depends on ``indexer``: percent of the CDI for ``cdi`` (102 is 102% of the CDI),
    percent a year for the others.
    """

    model_config = ConfigDict(extra="forbid")

    issuer: Optional[_Text] = None
    indexer: Optional[Indexer] = None
    rate: Optional[Annotated[Decimal, Field(ge=-20, le=300, decimal_places=4)]] = None
    issued_on: Optional[_Day] = None
    maturity_date: Optional[_Day] = None
    liquidity: Optional[Liquidity] = None

    @model_validator(mode="after")
    def _check_terms(self) -> "PaperTermsIn":
        if self.rate is not None:
            if self.indexer is None:
                raise ValueError("rate needs an indexer")
            # 1,1 no lugar de 110 seria lido como 1,1% do CDI.
            if self.indexer is Indexer.CDI and self.rate < _MIN_CDI_PERCENT:
                raise ValueError("in cdi, rate is a percentage: 110 means 110% of the CDI")
            if self.indexer is not Indexer.CDI and self.rate > 100:
                raise ValueError("rate is percent a year")
        if self.issued_on and self.maturity_date and self.maturity_date <= self.issued_on:
            raise ValueError("maturity_date must come after issued_on")
        return self


class NewPaperIn(PaperTermsIn):
    """A paper typed by the person, with its first application.

    ``code`` is the code at B3, or the name of a Tesouro bond ("Tesouro Selic 2029"). With it,
    a later import recognizes the same paper. Repeating ``idempotency_key`` gives back the
    paper already stored.
    """

    kind: PaperKind
    code: Optional[
        Annotated[
            str,
            StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9][\w +./-]{2,59}$"),
        ]
    ] = None
    applied_on: _Day
    amount: _Amount
    quantity: Optional[_Quantity] = None
    idempotency_key: UUID

    @model_validator(mode="after")
    def _check_code(self) -> "NewPaperIn":
        if self.kind is PaperKind.TREASURY and not self.code:
            raise ValueError("a Tesouro bond needs its name in code")
        if self.maturity_date and self.maturity_date <= self.applied_on:
            raise ValueError("maturity_date must come after applied_on")
        return self


class PaperMovementIn(BaseModel):
    """An application, a redemption or an interest payment, by the gross amount.

    Without ``quantity``, a redemption takes everything that is held on that day, and an
    application is converted by the price of the first one.
    """

    model_config = ConfigDict(extra="forbid")

    kind: Literal["application", "redemption", "interest"]
    movement_date: _Day
    amount: _Amount
    quantity: Optional[_Quantity] = None


class NewPaperMovementIn(PaperMovementIn):
    idempotency_key: UUID


class PaperMovementOut(BaseModel):
    """``opening``: the paper came from Posição, without history. ``sale``: sold at market
    price. ``amount`` is ``null`` only in an opening whose cost B3 does not tell."""

    id: str
    code: str
    name: str
    kind: Literal["application", "opening", "redemption", "sale", "interest"]
    movement_date: dt.date
    quantity: float
    amount: Optional[float] = None
    source: Literal["manual", "b3_movements", "b3_position"]


class RedemptionTaxOut(BaseModel):
    """Estimate for a redemption on ``value_date``, by the general rules."""

    iof: float
    income_tax: float
    net_value: float


class PaperOut(BaseModel):
    """A paper still held.

    ``basis`` tells where ``value`` comes from: ``reported`` by B3, ``estimated`` or ``cost``.
    With ``cost``, ``value`` is only what was applied, ``gain`` is ``null`` and ``cost_reason``
    tells why. ``rate`` is what the person told. Without it, ``inferred_rate`` is the one the
    app deduced, in the same unit, and ``rate_source`` tells from what: the value of ``report``
    or earlier ``redemptions`` of the same paper. Say that it was deduced and let the person
    correct it, sending ``rate``. ``observed_cdi_pct`` is what a deduced rate is worth in
    percent of the CDI. ``invested`` is ``null`` when B3 does not tell the cost.
    ``reported_quantity`` is present when it differs from ``quantity``. ``tax`` is ``null``
    when it cannot be calculated.
    """

    id: str
    code: str
    name: str
    kind: PaperKind
    issuer: Optional[str] = None
    indexer: Optional[Indexer] = None
    rate: Optional[float] = None
    issued_on: Optional[dt.date] = None
    maturity_date: Optional[dt.date] = None
    liquidity: Optional[Liquidity] = None
    is_matured: bool
    quantity: float
    invested: Optional[float] = None
    value: float
    value_date: dt.date
    basis: ValueBasis
    cost_reason: Optional[CostReason] = None
    observed_cdi_pct: Optional[float] = None
    rate_source: Optional[RateSource] = None
    inferred_rate: Optional[float] = None
    gain: Optional[float] = None
    gain_pct: Optional[float] = None
    tax: Optional[RedemptionTaxOut] = None
    reported_quantity: Optional[float] = None


class FixedIncomeTotalsOut(BaseModel):
    """``gain`` and ``estimated_tax`` add only the papers that have them. ``at_cost`` is the
    part of ``value`` that is only the amount applied."""

    value: float
    invested: float
    gain: float
    estimated_tax: float
    at_cost: float
    at_cost_count: int


class MissingHistoryOut(BaseModel):
    """More was redeemed than the portfolio knows was applied: an older file has the rest."""

    code: str
    name: str
    quantity: float


class FixedIncomeOut(BaseModel):
    totals: FixedIncomeTotalsOut
    papers: list[PaperOut]
    missing_history: list[MissingHistoryOut]
