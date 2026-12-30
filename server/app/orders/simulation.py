"""What happened to a simulated portfolio, decided from prices collected afterwards.

The rule everything here protects: an order only executes in a session that **opens after**
the confirmation, so nobody could know the price when confirming. Nothing is read or written
here; the job applies the answer.
"""

import hashlib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from math import prod

from app.market_data.calendar import last_session, next_session, opening
from app.market_data.models import Market, Split
from app.orders.models import OrderState, PendingOrder, RejectReason, SessionBar, Side
from app.portfolio.ledger import QuantityTimeline, positions_at
from app.portfolio.models import Transaction, TransactionKind, TransactionSource

_CENT = Decimal("0.01")
_ZERO = Decimal(0)
# Preço da B3 tem centavos; o float da fonte traz 38.41999816.
_PRICE_STEP = {Market.B3: _CENT, Market.CRYPTO: Decimal("1e-8")}
# Depois disso, ativo sem preço novo é ativo que não negociou, não coleta atrasada.
_PRICE_DEADLINE = timedelta(days=7)
_PAYOUT_KINDS = {
    "dividend": TransactionKind.DIVIDEND,
    "jcp": TransactionKind.JCP,
    "fii_income": TransactionKind.INCOME,
}


@dataclass(frozen=True, slots=True)
class SimulatedBook:
    portfolio_id: str
    initial_balance: Decimal
    cost_pct: Decimal
    transactions: list[Transaction]
    orders: list[PendingOrder]


@dataclass(frozen=True, slots=True)
class Filled:
    """The order executed in the session of ``bar``."""

    order: PendingOrder
    bar: SessionBar
    price: Decimal
    costs: Decimal

    @property
    def transaction(self) -> Transaction:
        return Transaction(
            asset_id=self.order.asset_id,
            kind=TransactionKind(self.order.side),
            trade_date=self.bar.trade_date,
            quantity=self.order.quantity,
            price=self.price,
            costs=self.costs,
            source=TransactionSource.ORDER,
        )


@dataclass(frozen=True, slots=True)
class Closed:
    """The order ended without executing."""

    order_id: str
    state: OrderState
    reason: RejectReason | None = None


@dataclass(frozen=True, slots=True)
class Happened:
    """A split or a payout of something held."""

    transaction: Transaction


Action = Filled | Closed | Happened


def settle(
    market: Market,
    book: SimulatedBook,
    bars: Mapping[int, Sequence[SessionBar]],
    splits: Mapping[int, Sequence[Split]],
    payouts: Mapping[int, Iterable[dict]],
    now: datetime,
) -> list[Action]:
    """Everything that can already be decided, in the order it happened.

    Running it again after the actions were stored decides nothing new.

    Args:
        bars: Sessions of each asset, oldest first, from ``traded_bars``.
        payouts: Payouts per unit of each asset, as ``PayoutSource`` lists them.
    """
    transactions = list(book.transactions)
    recorded = {t.fingerprint for t in transactions}
    actions: list[Action] = []
    # (dia, vez no dia, instante): evento da empresa antes dos negócios do mesmo dia.
    timeline: list[tuple[tuple, object]] = []
    for order in book.orders:
        outcome = _outcome(market, order, bars.get(order.asset_id, ()), splits, now)
        if isinstance(outcome, Closed):
            actions.append(outcome)
        elif outcome is not None:
            bar, price = outcome
            timeline.append(((bar.trade_date, 2, order.confirmed_at), (order, bar, price)))
    today = now.astimezone(timezone.utc).date()
    timeline += [
        ((split.ex_date, 0, now), (asset_id, split))
        for asset_id, asset_splits in splits.items()
        for split in asset_splits
        if split.ex_date <= today
    ]
    timeline += [
        ((payment, 1, now), (asset_id, kind, record_date, payment, rows))
        for (asset_id, kind, record_date, payment), rows in _paid(payouts, today).items()
    ]
    for (_, turn, _), what in sorted(timeline, key=lambda item: item[0]):
        if turn == 2:
            found: list[Action] = [_fill(*what, book, transactions)]
        elif turn == 1:
            found = _receive(*what, transactions)
        else:
            found = _split(*what, bars, transactions)
        for action in found:
            if isinstance(action, Closed):
                actions.append(action)
            elif action.transaction.fingerprint not in recorded or isinstance(action, Filled):
                actions.append(action)
                transactions.append(action.transaction)
    return actions


def cash_balance(initial: Decimal, transactions: Iterable[Transaction]) -> Decimal:
    """Fictitious money not invested."""
    balance = initial
    for t in transactions:
        if t.kind is TransactionKind.BUY:
            balance -= t.quantity * t.price + t.costs
        elif t.kind is TransactionKind.SELL:
            balance += t.quantity * t.price - t.costs
        elif t.kind.is_cash:
            balance += t.amount
    return balance


def trade_costs(quantity: Decimal, price: Decimal, cost_pct: Decimal) -> Decimal:
    return (quantity * price * cost_pct / 100).quantize(_CENT, ROUND_HALF_UP)


def traded_bars(
    market: Market, rows: Iterable[dict], splits: Iterable[Split], now: datetime
) -> list[SessionBar]:
    """Stored bars in the prices of each day.

    The source divides past prices by every later split; quantities of an order are the ones
    of its own day. Until there is a price in the new scale, no one can tell whether the
    older ones were already divided: then there are no bars.
    """
    rows, splits, step = list(rows), list(splits), _PRICE_STEP[market]
    if rows and any(split.ex_date > rows[-1]["trade_date"] for split in splits):
        return []
    bars = []
    for row in rows:
        day = row["trade_date"]
        opens_at = opening(market, day)
        if opens_at > now:
            continue
        ratio = prod((s.ratio for s in splits if s.ex_date > day), start=Decimal(1))
        prices = (
            (Decimal(str(row[name])) * ratio).quantize(step, ROUND_HALF_UP)
            for name in ("open", "high", "low")
        )
        bars.append(SessionBar(day, opens_at, *prices))
    return bars


def _outcome(
    market: Market,
    order: PendingOrder,
    bars: Sequence[SessionBar],
    splits: Mapping[int, Sequence[Split]],
    now: datetime,
) -> tuple[SessionBar, Decimal] | Closed | None:
    """The session and price of the execution, the end of the order, or nothing yet."""
    cancelled_at = order.cancel_requested_at
    ending = Closed(order.id, OrderState.CANCELLED if cancelled_at else OrderState.EXPIRED)
    first = next_session(market, order.confirmed_at)
    last = last_session(market, order.valid_until, cancelled_at)
    if last is None or last < first:
        return ending
    # Como na B3, o evento da empresa derruba a oferta com limite, escrito no preço antigo.
    split_on = min(
        (s.ex_date for s in splits.get(order.asset_id, ()) if first <= s.ex_date <= last),
        default=None,
    )
    for bar in bars:
        if not first <= bar.trade_date <= last:
            continue
        if order.limit_price is not None and split_on and bar.trade_date >= split_on:
            return Closed(order.id, OrderState.REJECTED, RejectReason.SPLIT)
        price = _price_reached(order, bar)
        if price is not None:
            return bar, price
    collected = bars[-1].trade_date if bars else date.min
    # A vela de cripto do dia ainda muda; a da B3 só é gravada depois do fechamento.
    is_last_known = collected >= last if market is Market.B3 else collected > last
    if is_last_known or now > opening(market, last) + _PRICE_DEADLINE:
        return ending
    return None


def _price_reached(order: PendingOrder, bar: SessionBar) -> Decimal | None:
    limit = order.limit_price
    if limit is None:
        return bar.open
    if order.side is Side.BUY:
        return min(bar.open, limit) if bar.low <= limit else None
    return max(bar.open, limit) if bar.high >= limit else None


def _fill(
    order: PendingOrder,
    bar: SessionBar,
    price: Decimal,
    book: SimulatedBook,
    transactions: list[Transaction],
) -> Filled | Closed:
    filled = Filled(order, bar, price, trade_costs(order.quantity, price, book.cost_pct))
    reason = None
    if order.side is Side.BUY:
        if cash_balance(book.initial_balance, [*transactions, filled.transaction]) < 0:
            reason = RejectReason.INSUFFICIENT_BALANCE
    elif _held(transactions, order.asset_id) < order.quantity:
        reason = RejectReason.INSUFFICIENT_QUANTITY
    return Closed(order.id, OrderState.REJECTED, reason) if reason else filled


def _split(
    asset_id: int,
    split: Split,
    bars: Mapping[int, Sequence[SessionBar]],
    transactions: list[Transaction],
) -> list[Happened]:
    """Whole units after the split; the fraction is paid at the first price of the new scale."""
    held = positions_at(transactions, split.ex_date - timedelta(days=1)).get(asset_id)
    bar = next((b for b in bars.get(asset_id, ()) if b.trade_date >= split.ex_date), None)
    if held is None or not held.quantity or bar is None:
        return []
    exact = held.quantity * split.ratio
    whole = exact.quantize(Decimal(1), ROUND_FLOOR)

    def entry(kind: TransactionKind, quantity: Decimal, **values) -> Happened:
        return _event(asset_id, kind, split.ex_date, quantity, f"split|{split.ex_date}", **values)

    if not whole:
        return [entry(TransactionKind.SELL, held.quantity, price=bar.open * split.ratio)]
    entries = []
    if split.ratio < 1:
        entries.append(entry(TransactionKind.REVERSE_SPLIT, whole))
    elif whole > held.quantity:
        entries.append(entry(TransactionKind.SPLIT, whole - held.quantity))
    if exact > whole:
        amount = ((exact - whole) * bar.open).quantize(_CENT, ROUND_HALF_UP)
        entries.append(entry(TransactionKind.REIMBURSEMENT, exact - whole, amount=amount))
    return entries


def _paid(payouts: Mapping[int, Iterable[dict]], today: date) -> dict[tuple, list[dict]]:
    """Payouts already paid. Two of the same kind and dates become one entry."""
    groups: dict[tuple, list[dict]] = {}
    for asset_id, rows in payouts.items():
        for row in rows:
            if row["payment_date"] and row["payment_date"] <= today:
                key = (asset_id, str(row["kind"]), row["record_date"], row["payment_date"])
                groups.setdefault(key, []).append(row)
    return groups


def _receive(
    asset_id: int,
    kind: str,
    record_date: date,
    payment_date: date,
    rows: list[dict],
    transactions: list[Transaction],
) -> list[Happened]:
    quantity = QuantityTimeline(transactions).on(asset_id, record_date)
    if not quantity:
        return []
    gross = sum(row["gross_per_unit"] for row in rows)
    # Sem regra de imposto, entra o valor cheio, como na tela de proventos.
    net = sum(
        row["gross_per_unit"] if row["net_per_unit"] is None else row["net_per_unit"]
        for row in rows
    )
    return [
        _event(
            asset_id,
            _PAYOUT_KINDS.get(kind, TransactionKind.INCOME),
            payment_date,
            quantity,
            f"payout|{kind}|{record_date}|{payment_date}",
            price=gross.quantize(Decimal("1e-8"), ROUND_HALF_UP),
            amount=(quantity * net).quantize(_CENT, ROUND_HALF_UP),
        )
    ]


def _event(
    asset_id: int, kind: TransactionKind, day: date, quantity: Decimal, origin: str, **values
) -> Happened:
    identity = f"{asset_id}|{kind}|{origin}"
    return Happened(
        Transaction(
            asset_id=asset_id,
            kind=kind,
            trade_date=day,
            quantity=quantity,
            source=TransactionSource.SIMULATION,
            fingerprint=hashlib.sha256(identity.encode()).hexdigest(),
            **values,
        )
    )


def _held(transactions: list[Transaction], asset_id: int) -> Decimal:
    position = positions_at(transactions).get(asset_id)
    return position.quantity if position else _ZERO
