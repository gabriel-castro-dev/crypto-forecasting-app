"""What fixed income and investment funds have in common in a portfolio.

Neither is traded on the exchange, so they do not enter the ledger of shares and quotas.
Each has its own tables and rules, and offers this interface to whoever adds up the wealth.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Protocol


class OffExchangeClass(StrEnum):
    FIXED_INCOME = "fixed_income"
    FUND = "fund"


class ValueBasis(StrEnum):
    """Where the value of a position comes from, from the best to the weakest."""

    REPORTED = "reported"  # informed by the bank, B3 or CVM
    ESTIMATED = "estimated"  # calculated from the rate
    COST = "cost"  # rate unknown: the amount invested


@dataclass(frozen=True, slots=True, kw_only=True)
class OffExchangePosition:
    """One paper or fund still held.

    Attributes:
        key: Code of the paper or CNPJ of the fund, unique in the portfolio.
        invested: Cost of what is still held, without what was redeemed.
        value: Gross value on ``value_date``, before income tax.
        maturity: Day the paper ends and the money comes back; ``None`` in funds.
        annual_rate: Gross yearly rate expected from now on, as a fraction (0.12 is 12%).
            ``None`` when unknown, and in funds.
        maturity_value: Gross value expected on ``maturity``; ``None`` when the rate is unknown.
        maturity_tax: Tax to be taken from it; ``None`` when there is no rule to work it out.
        needs_rate: The value is the amount invested only because nobody told the rate.
    """

    key: str
    asset_class: OffExchangeClass
    name: str
    invested: Decimal
    value: Decimal
    value_date: date
    basis: ValueBasis
    maturity: date | None = None
    annual_rate: Decimal | None = None
    maturity_value: Decimal | None = None
    maturity_tax: Decimal | None = None
    needs_rate: bool = False


@dataclass(frozen=True, slots=True)
class OffExchangeDay:
    """Value at the end of ``day`` and the money that entered (+) or left (-) on it."""

    day: date
    value: Decimal
    net_flow: Decimal


class OffExchangeBook(Protocol):
    """The fixed income or the funds of one portfolio."""

    def positions(self, today: date) -> list[OffExchangePosition]: ...

    def history(self, days: Sequence[date]) -> list[OffExchangeDay]:
        """One entry per day asked, in the same order. Flows of days in between are added
        to the next day asked, so that no money is lost."""
        ...

    def flows(self) -> list[tuple[date, Decimal]]:
        """Day and amount of everything that entered (+) or left (-), since the beginning."""
        ...
