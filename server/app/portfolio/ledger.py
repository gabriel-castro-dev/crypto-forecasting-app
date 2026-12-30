"""Quantity, average price and realized result, from a list of transactions.

``walk`` is the only place that knows how each kind of transaction changes a position.
Positions, performance and the check against B3 are all built from its steps.
"""

from bisect import bisect_right
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal

from app.portfolio.models import Transaction, TransactionKind, TransactionSource

_ZERO = Decimal(0)

# No mesmo dia: a posição informada vem primeiro, depois os eventos e a compra antes da venda.
_ORDER = {
    TransactionKind.INITIAL_POSITION: 0,
    TransactionKind.SPLIT: 1,
    TransactionKind.REVERSE_SPLIT: 1,
    TransactionKind.BONUS: 1,
    TransactionKind.ADJUSTMENT: 2,
    TransactionKind.BUY: 3,
    TransactionKind.SELL: 4,
}


@dataclass(frozen=True, slots=True)
class Position:
    """What is held of one asset.

    Attributes:
        cost: Total paid for the units held, fees included; ``None`` when some of them came
            without a price.
        realized: Result of the sales made so far; sales of units without a known cost do
            not count.
        has_missing_history: Some sale was larger than what the transactions explain.
    """

    quantity: Decimal = _ZERO
    cost: Decimal | None = _ZERO
    realized: Decimal = _ZERO
    has_missing_history: bool = False

    @property
    def average_price(self) -> Decimal | None:
        if self.cost is None or not self.quantity:
            return None
        return self.cost / self.quantity


@dataclass(frozen=True, slots=True)
class Step:
    """One transaction applied to its asset.

    Attributes:
        position: The position right after it.
        split_ratio: How many units each older unit became; 1 except in splits and bonuses.
        bought: Money put in by a purchase, fees included.
        sold: Money taken out by a sale, fees discounted.
        units_in_kind: Units that appeared or left without a trade (informed position,
            adjustment, sale of units without history).
        realized: Result of this sale, fees discounted; ``None`` when any unit sold has no
            known cost, and in anything that is not a sale.
        cost_returned: Part of the cost that an amortization gave back.
    """

    transaction: Transaction
    position: Position
    split_ratio: Decimal = Decimal(1)
    bought: Decimal = _ZERO
    sold: Decimal = _ZERO
    units_in_kind: Decimal = _ZERO
    realized: Decimal | None = None
    cost_returned: Decimal = _ZERO


def walk(transactions: Iterable[Transaction]) -> Iterator[Step]:
    """Apply, in order, every transaction that changes a quantity.

    Cash received is skipped, except amortization, which lowers the cost. Transactions
    without a recognized asset are skipped too.
    """
    positions: dict[int, Position] = {}
    for transaction in sorted(transactions, key=_sort_key):
        asset_id = transaction.asset_id
        if asset_id is None:
            continue
        # A Posição da B3 só abre a conta de quem não tem história: havendo lançamento
        # anterior, a quantidade dela serve para conferir, e a diferença é mostrada.
        if (
            transaction.source is TransactionSource.POSITION
            and transaction.kind is TransactionKind.INITIAL_POSITION
            and asset_id in positions
        ):
            continue
        step = _apply(positions.get(asset_id, Position()), transaction)
        if step is not None:
            positions[asset_id] = step.position
            yield step


def positions_at(
    transactions: Iterable[Transaction], day: date | None = None
) -> dict[int, Position]:
    """Position of each asset at the end of ``day`` (now, by default), zeroed ones included."""
    return {
        step.transaction.asset_id: step.position
        for step in walk(transactions)
        if day is None or step.transaction.trade_date <= day
    }


class QuantityTimeline:
    """How many units of each asset were held at the end of any day."""

    def __init__(self, transactions: Iterable[Transaction]):
        self._days: dict[int, list[date]] = {}
        self._quantities: dict[int, list[Decimal]] = {}
        for step in walk(transactions):
            asset_id = step.transaction.asset_id
            self._days.setdefault(asset_id, []).append(step.transaction.trade_date)
            self._quantities.setdefault(asset_id, []).append(step.position.quantity)

    def on(self, asset_id: int, day: date) -> Decimal:
        count = bisect_right(self._days.get(asset_id, []), day)
        return self._quantities[asset_id][count - 1] if count else _ZERO


def _sort_key(transaction: Transaction) -> tuple:
    return (
        transaction.trade_date,
        _ORDER.get(transaction.kind, 5),
        transaction.created_at,
        transaction.fingerprint or "",
    )


def _apply(held: Position, transaction: Transaction) -> Step | None:
    units, price = transaction.quantity, transaction.price
    match transaction.kind:
        case TransactionKind.BUY:
            spent = units * price + transaction.costs
            position = replace(held, quantity=held.quantity + units, cost=_add(held.cost, spent))
            return Step(transaction, position, bought=spent)
        case TransactionKind.SELL:
            return _sell(held, transaction)
        case TransactionKind.INITIAL_POSITION:
            # "Hoje tenho X": substitui o que os lançamentos anteriores somavam.
            cost = None if price is None else units * price + transaction.costs
            position = replace(held, quantity=units, cost=cost)
            return Step(transaction, position, units_in_kind=units - held.quantity)
        case TransactionKind.ADJUSTMENT:
            return _adjust(held, transaction)
        case TransactionKind.SPLIT:
            return _multiply(held, transaction, held.quantity + units, new_cost=_ZERO)
        case TransactionKind.BONUS:
            return _multiply(
                held, transaction, held.quantity + units, new_cost=units * (price or 0)
            )
        case TransactionKind.REVERSE_SPLIT:
            return _multiply(held, transaction, units, new_cost=_ZERO)
        case TransactionKind.AMORTIZATION if held.quantity and held.cost is not None:
            returned = min(held.cost, transaction.amount)
            position = replace(held, cost=held.cost - returned)
            return Step(transaction, position, cost_returned=returned)
    return None


def _sell(held: Position, transaction: Transaction) -> Step:
    units, price = transaction.quantity, transaction.price
    explained = min(units, held.quantity)
    remaining = held.quantity - explained
    cost, realized = held.cost, held.realized
    if held.average_price is not None:
        average = held.average_price
        # As taxas entram inteiras no resultado da parte que tem custo conhecido.
        realized += explained * (price - average) - transaction.costs
        cost = remaining * average
    if not remaining:
        cost = _ZERO  # posição zerada: o que for comprado depois tem custo conhecido
    position = Position(remaining, cost, realized, held.has_missing_history or explained < units)
    is_explained = held.average_price is not None and explained == units
    return Step(
        transaction,
        position,
        sold=units * price - transaction.costs,
        units_in_kind=units - explained,
        realized=realized - held.realized if is_explained else None,
    )


def _adjust(held: Position, transaction: Transaction) -> Step:
    units = max(transaction.quantity, -held.quantity)
    quantity = held.quantity + units
    price = transaction.price if transaction.price is not None else held.average_price
    if units < 0:
        average = held.average_price
        cost = None if average is None else quantity * average
    else:
        cost = None if price is None else _add(held.cost, units * price)
    if not quantity:
        cost = _ZERO
    return Step(transaction, replace(held, quantity=quantity, cost=cost), units_in_kind=units)


def _multiply(
    held: Position, transaction: Transaction, quantity: Decimal, new_cost: Decimal
) -> Step:
    if not held.quantity:
        # Evento de um ativo cuja compra não está na carteira: unidades sem história.
        position = replace(held, quantity=quantity, cost=None, has_missing_history=True)
        return Step(transaction, position, units_in_kind=quantity)
    position = replace(held, quantity=quantity, cost=_add(held.cost, new_cost))
    return Step(transaction, position, split_ratio=quantity / held.quantity)


def _add(cost: Decimal | None, more: Decimal) -> Decimal | None:
    return None if cost is None else cost + more
