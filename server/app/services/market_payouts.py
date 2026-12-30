"""Payouts announced by every followed company, with what the person will receive."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from enum import StrEnum

from app.portfolio.income import Income
from app.schemas.market_session import MarketPayoutOut, MarketPayoutsOut


class Owner(StrEnum):
    """Whose payouts to list."""

    ALL = "all"
    MINE = "mine"
    OTHERS = "others"


def list_payouts(
    upcoming: Sequence[dict],
    held: set[int],
    expected: Sequence[Income],
    owner: Owner = Owner.ALL,
    announced_since: date | None = None,
) -> list[MarketPayoutOut]:
    """``upcoming`` in the same order, filtered.

    An asset sold after the record date still pays, so it counts as the person's.

    Args:
        upcoming: What ``PayoutsService.upcoming`` returned.
        held: Ids of the assets held today.
        expected: What the portfolio should receive.
    """
    rows = []
    for payout in upcoming:
        income = next((entry for entry in expected if _is_same(entry, payout)), None)
        is_mine = payout["asset_id"] in held or income is not None
        if owner is not Owner.ALL and is_mine != (owner is Owner.MINE):
            continue
        if announced_since and payout["announced_on"] < announced_since:
            continue
        rows.append(
            MarketPayoutOut.model_validate(
                {name: payout[name] for name in _COPIED}
                | {
                    "is_held": payout["asset_id"] in held,
                    "you_receive": income and income.known_amount,
                    "tax_status": income.tax_status if income else payout["tax_status"],
                }
            )
        )
    return rows


def page(rows: list[MarketPayoutOut], limit: int, offset: int) -> MarketPayoutsOut:
    return MarketPayoutsOut(total=len(rows), items=rows[offset : offset + limit])


_COPIED = (
    "symbol",
    "name",
    "asset_class",
    "kind",
    "gross_per_unit",
    "net_per_unit",
    "record_date",
    "payment_date",
    "announced_on",
)


def _is_same(income: Income, payout: dict) -> bool:
    return (
        income.asset_id == payout["asset_id"]
        and income.kind == payout["kind"]
        and income.record_date == payout["record_date"]
        and income.payment_date == payout["payment_date"]
        and income.gross_amount
        == (income.quantity * payout["gross_per_unit"]).quantize(Decimal("0.01"))
    )
