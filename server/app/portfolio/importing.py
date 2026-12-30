"""Decides what a set of B3 reports adds to a portfolio, before anything is written."""

import hashlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal

from app.market_data.calendar import settlement_date
from app.portfolio.b3_format import RENAMED
from app.portfolio.b3_statement import Statement
from app.portfolio.fixed_income_import import FixedIncomePlan
from app.portfolio.ledger import positions_at
from app.portfolio.models import Transaction, TransactionKind, TransactionSource

_TYPED_SOURCES = {TransactionSource.MANUAL, TransactionSource.ORDER}
_TRADES = {TransactionKind.BUY, TransactionKind.SELL}
# Validade máxima de uma ordem: quem responde "já executei" muito depois ainda cabe aqui.
_LATE_ANSWER = timedelta(days=90)


@dataclass(frozen=True, slots=True)
class UnknownSymbol:
    """A symbol from the files that is not in the asset registry."""

    source_symbol: str
    quantity: Decimal
    first_date: date
    suggested_symbol: str | None


@dataclass(slots=True)
class ImportPlan:
    """What will be written.

    Attributes:
        new: Transactions of known assets.
        pending: Transactions kept without an asset until the person tells which one it is.
        existing: Rows of the files that the portfolio already has.
        matches: ``(transaction id, fingerprint)`` of entries typed by the person, or made
            by an order, that a row of the files confirms.
        holdings: Units by symbol according to B3, on ``holdings_date``.
        assets: Asset of each known symbol of the files.
        lookalikes: Date of the order entry that may be the same trade as a new row, by
            fingerprint. The dates do not match, so only the person can tell.
        fixed_income: Papers and their movements; ``None`` while the app has no table for
            them, and then only what is traded on the exchange is written.
    """

    new: list[Transaction] = field(default_factory=list)
    pending: list[Transaction] = field(default_factory=list)
    existing: int = 0
    matches: list[tuple[str, str]] = field(default_factory=list)
    unknown: list[UnknownSymbol] = field(default_factory=list)
    holdings: dict[str, Decimal] = field(default_factory=dict)
    holdings_date: date | None = None
    periods: list[tuple[date, date]] = field(default_factory=list)
    reports: list[str] = field(default_factory=list)
    assets: dict[str, int] = field(default_factory=dict)
    lookalikes: dict[str, date] = field(default_factory=dict)
    fixed_income: FixedIncomePlan | None = None

    @property
    def is_empty(self) -> bool:
        has_fixed_income = self.fixed_income and not self.fixed_income.is_empty
        return not (self.new or self.pending or self.matches or self.holdings or has_fixed_income)


def plan_import(
    statements: Iterable[Statement],
    existing: list[Transaction],
    asset_ids: Mapping[str, int],
    chosen: Mapping[str, int] | None = None,
) -> ImportPlan:
    """Compare the reports with the portfolio.

    Args:
        existing: Every transaction of the portfolio.
        asset_ids: Registry, by symbol.
        chosen: Asset the person picked for a symbol the registry does not have.
    """
    statements = list(statements)
    plan = ImportPlan(reports=sorted({statement.report for statement in statements}))
    known = {
        # O que a pessoa já respondeu em outra importação vale de novo, mas nunca no lugar
        # do cadastro: ela pode ter trocado o ativo de um lançamento só.
        **{t.source_symbol: t.asset_id for t in existing if t.source_symbol and t.asset_id},
        **asset_ids,
        **(chosen or {}),
    }

    # Linhas repetidas entre arquivos têm a mesma impressão digital e entram uma vez.
    rows = {t.fingerprint: t for s in statements for t in s.transactions}
    seen = {t.fingerprint for t in existing} | {t.matched_fingerprint for t in existing}
    typed = [
        t
        for t in existing
        if t.source in _TYPED_SOURCES and t.kind in _TRADES and not t.matched_fingerprint
    ]
    for fingerprint, row in rows.items():
        if fingerprint in seen:
            plan.existing += 1
            continue
        row = replace(row, asset_id=known.get(row.source_symbol))
        same_trade = find_equivalent(row, typed)
        if same_trade:
            typed = [t for t in typed if t not in same_trade]
            plan.matches += [(t.id, fingerprint) for t in same_trade]
            plan.existing += 1
        else:
            (plan.new if row.asset_id else plan.pending).append(row)

    plan.lookalikes = _order_lookalikes(plan.new, typed)
    plan.periods = [(s.first_day, s.last_day) for s in statements if s.first_day]
    _add_holdings(plan, statements, existing, known)
    plan.unknown = describe_unknown(plan.pending, asset_ids)
    symbols = {t.source_symbol for t in plan.new} | plan.holdings.keys()
    plan.assets = {symbol: known[symbol] for symbol in symbols if symbol in known}
    return plan


def find_equivalent(row: Transaction, typed: Iterable[Transaction]) -> list[Transaction]:
    """Entries that describe the same trade as a row of the file.

    B3 sums the trades of a day into one row and dates it by the settlement, so an entry
    matches on any day from the trade to the settlement, and several entries of one day
    match together when they add up to the row.
    """
    if row.kind not in _TRADES or row.asset_id is None:
        return []
    settled_on = settlement_date(row.trade_date)
    candidates = [
        t
        for t in typed
        if t.asset_id == row.asset_id
        and t.kind is row.kind
        and row.trade_date <= t.trade_date <= settled_on
    ]
    for candidate in sorted(candidates, key=lambda t: t.trade_date):
        if candidate.quantity == row.quantity:
            return [candidate]
    for day in sorted({t.trade_date for t in candidates}):
        same_day = [t for t in candidates if t.trade_date == day]
        if sum(t.quantity for t in same_day) == row.quantity:
            return same_day
    return []


def find_imported(entry: Transaction, existing: Iterable[Transaction]) -> Transaction | None:
    """The imported row that already describes ``entry``, a trade told only afterwards.

    The rule is the one of the import, so the order in which the two arrive does not matter.
    """
    existing = list(existing)
    typed = [
        t
        for t in existing
        if t.source in _TYPED_SOURCES and t.kind in _TRADES and not t.matched_fingerprint
    ]
    return next(
        (
            row
            for row in existing
            if row.source is TransactionSource.MOVEMENTS
            and entry in find_equivalent(row, [*typed, entry])
        ),
        None,
    )


def find_lookalike(
    entry: Transaction, existing: Iterable[Transaction], since: date
) -> Transaction | None:
    """The imported row that may be ``entry`` told with the wrong date.

    Same asset, operation and quantity, in any session from ``since``. It is not proof: who
    buys the same quantity every month has several of them.
    """
    rows = [
        row
        for row in existing
        if row.source is TransactionSource.MOVEMENTS
        and _is_same_trade(row, entry)
        and row.trade_date >= since
    ]
    return min(rows, key=lambda row: abs(row.trade_date - entry.trade_date), default=None)


def _order_lookalikes(new: list[Transaction], typed: list[Transaction]) -> dict[str, date]:
    """Orders the person said were executed on a later day than the row of the file."""
    waiting = [t for t in typed if t.source is TransactionSource.ORDER]
    found = {}
    for row in sorted(new, key=lambda t: t.trade_date, reverse=True):
        late = [
            t
            for t in waiting
            if _is_same_trade(row, t)
            and row.trade_date < t.trade_date <= row.trade_date + _LATE_ANSWER
        ]
        if late:
            closest = min(late, key=lambda t: t.trade_date)
            waiting.remove(closest)
            found[row.fingerprint] = closest.trade_date
    return found


def _is_same_trade(row: Transaction, entry: Transaction) -> bool:
    return row.kind in _TRADES and (row.asset_id, row.kind, row.quantity) == (
        *(entry.asset_id, entry.kind),
        entry.quantity,
    )


@dataclass(frozen=True, slots=True)
class Difference:
    """An asset whose calculated quantity is not the one B3 informs."""

    asset_id: int
    computed_quantity: Decimal
    reported_quantity: Decimal


def find_differences(
    transactions: Iterable[Transaction], reported: Mapping[int, Decimal], day: date
) -> list[Difference]:
    """Compare the portfolio with the quantities B3 informed on ``day``.

    B3 counts a trade only after it settles. A fraction of a unit is not a difference: it
    leaves the custody weeks before its sale shows up as money.
    """
    settled = [
        replace(t, trade_date=settlement_date(t.trade_date)) if t.kind in _TRADES else t
        for t in transactions
    ]
    computed = positions_at(settled, day)
    differences = []
    for asset_id in sorted(computed.keys() | reported.keys()):
        ours = computed[asset_id].quantity if asset_id in computed else Decimal(0)
        theirs = reported.get(asset_id, Decimal(0))
        if abs(ours - theirs) >= 1:
            differences.append(Difference(asset_id, ours, theirs))
    return differences


def _add_holdings(
    plan: ImportPlan,
    statements: list[Statement],
    existing: list[Transaction],
    known: Mapping[str, int],
) -> None:
    """Keep the latest position and use it to open assets that have no history at all."""
    positions = [s for s in statements if s.report == "position"]
    if not positions:
        return
    latest = max(positions, key=lambda s: s.holdings_date)
    plan.holdings, plan.holdings_date = latest.holdings, latest.holdings_date
    moved = [t for t in [*existing, *plan.new, *plan.pending] if not t.kind.is_cash]
    with_history = {t.asset_id for t in moved if t.asset_id} | {t.source_symbol for t in moved}
    for symbol, quantity in latest.holdings.items():
        asset_id = known.get(symbol)
        if not quantity or symbol in with_history or asset_id in with_history:
            continue
        opening = Transaction(
            asset_id=asset_id,
            source_symbol=symbol,
            kind=TransactionKind.INITIAL_POSITION,
            trade_date=latest.holdings_date,
            quantity=quantity,
            source=TransactionSource.POSITION,
            fingerprint=hashlib.sha256(
                f"position|{symbol}|{latest.holdings_date}|{quantity.normalize():f}".encode()
            ).hexdigest(),
        )
        (plan.new if asset_id else plan.pending).append(opening)


def describe_unknown(
    pending: list[Transaction], asset_ids: Mapping[str, int]
) -> list[UnknownSymbol]:
    """Sum up what waits for the person, by symbol."""
    unknown = []
    for symbol in sorted({t.source_symbol for t in pending}):
        rows = [t for t in pending if t.source_symbol == symbol]
        entries = [
            t for t in rows if t.kind in (TransactionKind.BUY, TransactionKind.INITIAL_POSITION)
        ]
        suggestion = RENAMED.get(symbol)
        unknown.append(
            UnknownSymbol(
                source_symbol=symbol,
                quantity=sum((t.quantity for t in entries or rows[:1]), Decimal(0)),
                first_date=min(t.trade_date for t in rows),
                suggested_symbol=suggestion if suggestion in asset_ids else None,
            )
        )
    return unknown
