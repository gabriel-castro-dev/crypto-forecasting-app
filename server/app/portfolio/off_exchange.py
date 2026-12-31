"""What fixed income and investment funds have in common in a portfolio.

Neither is traded on the exchange, so they do not enter the ledger of shares and quotas.
Each has its own tables and rules, and offers this interface to whoever adds up the wealth.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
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


class Debtor(StrEnum):
    BANK = "bank"
    GOVERNMENT = "government"
    COMPANY = "company"


class Guarantee(StrEnum):
    FGC = "fgc"
    GOVERNMENT = "government"
    NONE = "none"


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
        kind: Kind of paper, such as ``lci``; ``None`` in funds.
        label: Short name of the kind, or of the bond: "LCI", "Tesouro Selic 2029".
        issuer: Bank or company that owes the money; ``None`` when the file does not tell.
        debtor: Who has to pay it back; ``None`` in funds.
        guarantee: Who pays if the issuer breaks.
        sellable_from: Day from which it can be sold at the price of the day; ``None`` when
            that is not known.
        is_tax_free: Its gain pays no income tax, by the rules known today.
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
    kind: str | None = None
    label: str = ""
    issuer: str | None = None
    debtor: Debtor | None = None
    guarantee: Guarantee = Guarantee.NONE
    sellable_from: date | None = None
    is_tax_free: bool = False


@dataclass(frozen=True, slots=True)
class OffExchangeDay:
    """Value at the end of ``day`` and the money that entered (+) or left (-) on it."""

    day: date
    value: Decimal
    net_flow: Decimal


# Atraso normal de uma cota ou de um valor informado: até aqui, o valor ainda é atual.
VALUE_DELAY = timedelta(days=10)


class IdleReason(StrEnum):
    """What is missing for a value to move."""

    NO_RATE = "no_rate"  # the person can tell it
    NO_INDEX = "no_index"  # the paper follows an index that is not followed here
    NO_QUOTA = "no_quota"  # the fund never had a quota
    OLD_VALUE = "old_value"  # nothing newer than the last value informed


@dataclass(frozen=True, slots=True, kw_only=True)
class IdleMoney:
    """Money of one paper or fund whose value stopped for lack of data.

    Compared with an index, it would look like money that lost to it. ``start_value`` and
    ``moves`` are what to take out of the comparison.

    Attributes:
        since: Day of the last value known.
        value: What it counts for at the end of the period; zero when it already left.
        start_value: What was already stopped at the start of the period.
        moves: What stops counting (+) and what is no longer there to leave (-), by day.
    """

    key: str
    asset_class: OffExchangeClass
    name: str
    reason: IdleReason
    since: date
    value: Decimal
    start_value: Decimal
    moves: list[tuple[date, Decimal]]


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

    def unit_prices(self, start: date) -> dict[str, list[tuple[date, float]]]:
        """Price of one unit on each day since ``start``, by key, of what has a price that
        moves; empty in fixed income, whose value only follows a rate."""
        ...

    def idle(self, start: date, until: date) -> list[IdleMoney]:
        """Money that stopped before ``until``, seen from the end of ``start``."""
        ...
