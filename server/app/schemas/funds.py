"""Schemas for the investment funds of a portfolio. Money in reais, percentages in points."""

import datetime as dt
from decimal import Decimal
from typing import Annotated, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.portfolio.funds import FundMovementKind, FundTaxRule
from app.portfolio.off_exchange import ValueBasis

FundNameIn = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
# Com ou sem pontuação. Desde 2026, o CNPJ pode ter letras.
CnpjIn = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_upper=True, pattern=r"^[0-9A-Za-z./-]{14,18}$", max_length=18
    ),
]


class FundOptionOut(BaseModel):
    """A fund of the CVM registry."""

    model_config = ConfigDict(extra="ignore")

    cnpj: str
    name: str
    fund_class: Optional[str] = None


class FundChoiceIn(BaseModel):
    """Which fund of CVM a name of the statement is."""

    model_config = ConfigDict(extra="forbid")

    fund_name: FundNameIn
    cnpj: CnpjIn


class FundsIdentifiedOut(BaseModel):
    lines: int


class NewFundMovementIn(BaseModel):
    """An application or redemption typed by the person, by ``cnpj`` or by ``fund_name``.

    With a name that may be of more than one fund, the entry is stored and the fund comes
    with ``candidates`` in ``/funds``. Sending the same ``idempotency_key`` again gives back
    the entry already stored.
    """

    model_config = ConfigDict(extra="forbid")

    cnpj: Optional[CnpjIn] = None
    fund_name: Optional[FundNameIn] = None
    kind: Literal["application", "redemption"] = "application"
    amount: Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]
    trade_date: Optional[dt.date] = Field(
        default=None, ge=dt.date(1990, 1, 1), description="hoje, quando omitida"
    )
    idempotency_key: Optional[UUID] = None

    @model_validator(mode="after")
    def _check(self) -> "NewFundMovementIn":
        if not (self.cnpj or self.fund_name):
            raise ValueError("inform cnpj or fund_name")
        return self


class FundMovementOut(BaseModel):
    """``units`` and ``quota`` are ``null`` in typed entries: they come from the CVM quota.

    In ``come_cotas``, the half-yearly tax, ``gross`` is the tax. Only ``manual`` entries can
    be deleted one by one; the others leave with their import.
    """

    id: str
    fund_name: str
    cnpj: Optional[str] = None
    kind: FundMovementKind
    trade_date: dt.date
    units: Optional[float] = None
    quota: Optional[float] = None
    gross: float
    iof: float
    income_tax: float
    source: Literal["statement", "manual"]


class FundOut(BaseModel):
    """One fund still held.

    ``gross`` is on ``value_date``. ``value_basis``: ``reported``, by CVM or the bank;
    ``estimated``, when some units were calculated by the app; ``cost``, while there is no
    quota. ``quota_source`` tells which quota is in use: the statement counts until CVM
    publishes a newer one.

    ``income_tax``, ``iof`` and ``net`` are what would remain if everything were redeemed:
    from the statement or ``estimated``; ``null`` when the app cannot estimate, because the
    term of the fund (``tax_rule`` ``unknown``) or part of the purchases is not known.
    ``invested``, ``result`` and ``result_pct`` are ``null`` with ``has_missing_history``: the
    statement does not go back to the first purchase.

    ``cnpj`` is ``null`` while the fund was not found at CVM: ``candidates`` has the closest
    ones, to answer in ``/funds/identify``.
    """

    key: str
    name: str
    statement_name: str
    cnpj: Optional[str] = None
    tax_rule: FundTaxRule
    units: Optional[float] = None
    quota: Optional[float] = None
    quota_source: Optional[Literal["cvm", "statement"]] = None
    value_date: dt.date
    value_basis: ValueBasis
    invested: Optional[float] = None
    gross: float
    income_tax: Optional[float] = None
    iof: Optional[float] = None
    net: Optional[float] = None
    tax_source: Optional[Literal["statement", "estimated"]] = None
    result: Optional[float] = None
    result_pct: Optional[float] = None
    has_missing_history: bool
    candidates: list[FundOptionOut] = []
    movements: list[FundMovementOut]


class FundTotalsOut(BaseModel):
    """Sum of the funds. A total is ``null`` when some fund does not have that value."""

    gross: float
    invested: Optional[float] = None
    taxes: Optional[float] = None
    net: Optional[float] = None
    result: Optional[float] = None
    result_pct: Optional[float] = None


class PortfolioFundsOut(BaseModel):
    """Largest first. ``result`` is before tax."""

    totals: FundTotalsOut
    funds: list[FundOut]


class ImportFundOut(BaseModel):
    """A fund found in the statements.

    ``new`` and ``existing`` count movements. ``cnpj`` is ``null`` when more than one fund, or
    none, has this name: ask which of ``candidates`` it is and send ``fund_choices``. Without
    an answer the import goes on, with the value of the statement.
    """

    fund_name: str
    cnpj: Optional[str] = None
    official_name: Optional[str] = None
    candidates: list[FundOptionOut] = []
    new: int
    existing: int
    is_new_balance: bool
    balance_date: Optional[dt.date] = None
    units: Optional[float] = None
    gross: Optional[float] = None
    net: Optional[float] = None
