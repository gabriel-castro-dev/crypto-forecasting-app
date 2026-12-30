"""Records shared by the portfolio rules."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum


class TransactionKind(StrEnum):
    BUY = "buy"
    SELL = "sell"
    INITIAL_POSITION = "initial_position"
    ADJUSTMENT = "adjustment"
    SPLIT = "split"
    REVERSE_SPLIT = "reverse_split"
    BONUS = "bonus"
    DIVIDEND = "dividend"
    JCP = "jcp"
    INCOME = "income"
    AMORTIZATION = "amortization"
    REIMBURSEMENT = "reimbursement"

    @property
    def is_cash(self) -> bool:
        """Money received, which never changes the quantity."""
        return self in _CASH_KINDS


_CASH_KINDS = {
    TransactionKind.DIVIDEND,
    TransactionKind.JCP,
    TransactionKind.INCOME,
    TransactionKind.AMORTIZATION,
    TransactionKind.REIMBURSEMENT,
}


class TransactionSource(StrEnum):
    MANUAL = "manual"
    MOVEMENTS = "b3_movements"
    POSITION = "b3_position"
    ORDER = "order"
    SIMULATION = "simulation"


@dataclass(frozen=True, slots=True, kw_only=True)
class Transaction:
    """One entry of a portfolio.

    Attributes:
        asset_id: ``None`` while the symbol from the file is not recognized.
        trade_date: Session of the trade, or the day an event was credited.
        quantity: Units. In a split, the units credited; in a reverse split, the total
            after it; in an adjustment, the difference, which can be negative.
        price: Per unit; ``None`` when unknown.
        costs: Fees, always a cost for the person.
        amount: Net money received, for cash kinds.
        idempotency_key: Sent with an entry typed by the person, so that sending it again
            does not store it twice.
    """

    asset_id: int | None
    kind: TransactionKind
    trade_date: date
    quantity: Decimal
    price: Decimal | None = None
    costs: Decimal = Decimal(0)
    amount: Decimal | None = None
    source: TransactionSource = TransactionSource.MANUAL
    source_symbol: str | None = None
    fingerprint: str | None = None
    matched_fingerprint: str | None = None
    idempotency_key: str | None = None
    id: str | None = None
    created_at: str = ""
