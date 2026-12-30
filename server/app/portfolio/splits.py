"""Finds the splits that changed what the person holds and are not in the portfolio yet."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_DOWN, Decimal

from app.market_data.models import AnnouncedSplit, SplitKind
from app.portfolio.ledger import Step, walk
from app.portfolio.models import Transaction, TransactionKind

_SPLITS = {TransactionKind.SPLIT, TransactionKind.REVERSE_SPLIT, TransactionKind.BONUS}
# Quantidade informada depois do evento já é a nova.
_INFORMED = {TransactionKind.INITIAL_POSITION, TransactionKind.ADJUSTMENT}
# Quem lança à mão pode usar a data-com, que vem antes, até de um feriado prolongado.
_EARLY_ENTRY = timedelta(days=5)
# "33,33333333%" de 300 são 100, não 99,99999999.
_ROUNDING = Decimal("1e-6")


@dataclass(frozen=True, slots=True)
class MissingSplit:
    """A split without its entry.

    Attributes:
        quantity_after: Whole units; the fraction is sold by the exchange.
    """

    asset_id: int
    split: AnnouncedSplit
    quantity_before: Decimal
    quantity_after: Decimal

    @property
    def entry_quantity(self) -> Decimal:
        """What the entry of this split has to say, as ``Transaction.quantity`` defines it."""
        if self.split.kind is SplitKind.REVERSE_SPLIT:
            return self.quantity_after
        return self.quantity_after - self.quantity_before


def find_missing_splits(
    transactions: Iterable[Transaction],
    splits: Mapping[int, Iterable[AnnouncedSplit]],
    today: date,
) -> list[MissingSplit]:
    """The oldest split of each asset that is not entered: the next one depends on it."""
    steps: dict[int, list[Step]] = defaultdict(list)
    for step in walk(transactions):
        steps[step.transaction.asset_id].append(step)
    missing = []
    for asset_id, asset_splits in splits.items():
        own = steps.get(asset_id, [])
        entered = [step.transaction for step in own if step.transaction.kind in _SPLITS]
        informed = [s.transaction.trade_date for s in own if s.transaction.kind in _INFORMED]
        for split in sorted(asset_splits, key=lambda s: s.ex_date):
            if split.ex_date > today:
                break
            entry = next((t for t in entered if _is_entry_of(t, split)), None)
            if entry is not None:
                entered.remove(entry)
                continue
            earlier = [s for s in own if s.transaction.trade_date < split.ex_date]
            before = earlier[-1].position.quantity if earlier else Decimal(0)
            after = _whole(before * split.ratio)
            if after == before or any(day >= split.ex_date for day in informed):
                continue
            missing.append(MissingSplit(asset_id, split, before, after))
            break
    return missing


def _is_entry_of(transaction: Transaction, split: AnnouncedSplit) -> bool:
    """The exchange credits the units days later, and the person may take months to tell."""
    is_reverse = transaction.kind is TransactionKind.REVERSE_SPLIT
    return is_reverse == (split.ratio < 1) and (
        transaction.trade_date >= split.ex_date - _EARLY_ENTRY
    )


def _whole(units: Decimal) -> Decimal:
    return units.quantize(_ROUNDING).to_integral_value(ROUND_DOWN)
