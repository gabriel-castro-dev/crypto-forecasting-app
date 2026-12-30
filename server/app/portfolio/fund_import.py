"""Decides what fund statements add to a portfolio, before anything is written."""

import hashlib
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import timedelta

from app.portfolio.b3_format import normalize
from app.portfolio.funds import FundBalance, FundMovement
from app.portfolio.inter_funds import FundStatement

# O banco pode datar o pedido alguns dias depois do que a pessoa lembra.
_SAME_ENTRY = timedelta(days=5)


@dataclass(slots=True)
class FundImportPlan:
    """What will be written.

    Attributes:
        existing: Lines of the files that the portfolio already has.
        superseded: Ids of the entries typed by the person that a line describes.
    """

    movements: list[FundMovement] = field(default_factory=list)
    balances: list[FundBalance] = field(default_factory=list)
    existing: int = 0
    superseded: list[str] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not (self.movements or self.balances)


def plan_fund_import(
    statements: Iterable[FundStatement],
    movements: Iterable[FundMovement],
    balances: Iterable[FundBalance],
    cnpjs: Mapping[str, str | None],
) -> FundImportPlan:
    """Compare the statements with the portfolio.

    Args:
        movements, balances: What the portfolio already has.
        cnpjs: CNPJ of each fund name of the files, or ``None`` while it is not known.
    """
    plan = FundImportPlan()
    stored = {row.fingerprint for row in movements}
    typed = [row for row in movements if row.is_manual and not row.superseded]
    rows = {
        row.fingerprint: row
        for statement in statements
        for row in _with_fingerprints(statement.movements)
    }
    for fingerprint, row in rows.items():
        if fingerprint in stored:
            plan.existing += 1
            continue
        row = replace(row, cnpj=cnpjs.get(row.fund_name))
        same = next((entry for entry in typed if _is_same_entry(entry, row)), None)
        if same:
            typed.remove(same)
            plan.superseded.append(same.id)
        plan.movements.append(row)

    known = {_balance_key(row) for row in balances}
    for statement in statements:
        for row in statement.balances:
            if _balance_key(row) not in known:
                known.add(_balance_key(row))
                plan.balances.append(replace(row, cnpj=cnpjs.get(row.fund_name)))
    return plan


def _with_fingerprints(rows: list[FundMovement]) -> Iterable[FundMovement]:
    """Two equal applications on one day are legitimate: the count tells them apart."""
    seen: Counter[str] = Counter()
    for row in rows:
        content = "|".join(
            [normalize(row.fund_name), row.kind, row.day.isoformat()]
            + [f"{value.normalize():f}" for value in (row.units, row.quota, row.gross)]
        )
        seen[content] += 1
        digest = hashlib.sha256(f"inter|{content}|{seen[content]}".encode()).hexdigest()
        yield replace(row, fingerprint=digest)


def _is_same_entry(entry: FundMovement, row: FundMovement) -> bool:
    is_same_fund = (
        entry.cnpj == row.cnpj
        if entry.cnpj and row.cnpj
        else normalize(entry.fund_name) == normalize(row.fund_name)
    )
    return (
        is_same_fund
        and (entry.kind, entry.gross) == (row.kind, row.gross)
        and abs(entry.day - row.day) <= _SAME_ENTRY
    )


def _balance_key(row: FundBalance) -> tuple:
    return normalize(row.fund_name), row.day, row.units, row.gross
