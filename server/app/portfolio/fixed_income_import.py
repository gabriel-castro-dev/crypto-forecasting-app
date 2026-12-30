"""Decides what a set of B3 reports adds to the fixed income of a portfolio."""

import hashlib
from collections.abc import Iterable
from dataclasses import dataclass, field

from app.portfolio.b3_statement import Statement
from app.portfolio.fixed_income import (
    MovementKind,
    Paper,
    PaperMovement,
    ReportedValue,
    missing_quantity,
)


@dataclass(slots=True)
class FixedIncomePlan:
    """What will be written.

    Attributes:
        papers: Every paper the new movements or values refer to.
        existing: Rows of the files that the portfolio already has.
        matches: ``(movement id, fingerprint)`` of movements typed by the person that a row
            of the files confirms.
    """

    papers: dict[str, Paper] = field(default_factory=dict)
    new: list[PaperMovement] = field(default_factory=list)
    existing: int = 0
    matches: list[tuple[str, str]] = field(default_factory=list)
    reports: list[ReportedValue] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not (self.new or self.matches or self.reports)


def plan_fixed_income(
    statements: Iterable[Statement], existing: Iterable[PaperMovement]
) -> FixedIncomePlan:
    """Compare the reports with every movement the portfolio has."""
    # A Posição descreve melhor o papel: emissor, índice e vencimento.
    statements = sorted(statements, key=lambda s: s.report != "position")
    existing = list(existing)
    plan = FixedIncomePlan()
    papers: dict[str, Paper] = {}
    for statement in statements:
        for code, paper in statement.papers.items():
            papers[code] = papers[code].filled_with(paper) if code in papers else paper

    seen = {m.fingerprint for m in existing if m.fingerprint}
    typed = [m for m in existing if not m.fingerprint]
    rows = {m.fingerprint: m for s in statements for m in s.paper_movements}
    for fingerprint, row in rows.items():
        same = next((m for m in typed if _is_same(m, row)), None)
        if fingerprint in seen:
            plan.existing += 1
        elif same:
            typed.remove(same)
            plan.matches.append((same.id, fingerprint))
            plan.existing += 1
        else:
            plan.new.append(row)

    positions = [s for s in statements if s.report == "position"]
    if positions:
        latest = max(positions, key=lambda s: s.holdings_date)
        known: dict[str, list[PaperMovement]] = {}
        for movement in [*existing, *plan.new]:
            known.setdefault(movement.code, []).append(movement)
        # Resgate sem a aplicação, de planilha que cobre poucos meses, não explica o que sobrou.
        explained = {code for code, moves in known.items() if not missing_quantity(moves)}
        plan.reports = [h.reported(latest.holdings_date) for h in latest.paper_holdings.values()]
        plan.new += [
            _opening(holding, latest.holdings_date)
            for code, holding in latest.paper_holdings.items()
            if code not in explained
        ]
    used = {m.code for m in plan.new} | {r.code for r in plan.reports}
    plan.papers = {code: paper for code, paper in papers.items() if code in used}
    return plan


def _is_same(typed: PaperMovement, row: PaperMovement) -> bool:
    return (typed.code, typed.kind.is_exit, typed.movement_date, typed.amount) == (
        *(row.code, row.kind.is_exit, row.movement_date),
        row.amount,
    )


def _opening(holding, day) -> PaperMovement:
    text = f"position|{holding.code}|{day}|{holding.quantity.normalize():f}"
    return PaperMovement(
        code=holding.code,
        kind=MovementKind.OPENING,
        movement_date=day,
        quantity=holding.quantity,
        amount=holding.applied,
        unit_price=holding.value / holding.quantity,
        source="b3_position",
        fingerprint=hashlib.sha256(text.encode()).hexdigest(),
    )
