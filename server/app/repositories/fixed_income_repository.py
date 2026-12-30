"""Reads and writes for fixed income. Every query runs as the signed-in person (RLS)."""

from datetime import date
from decimal import Decimal

from app.portfolio.fixed_income import (
    Indexer,
    MovementKind,
    Paper,
    PaperKind,
    PaperMovement,
    ReportedValue,
)
from app.repositories.base import BaseRepository

# Como texto, o numeric chega sem passar por ponto flutuante.
_PAPER_COLUMNS = (
    "id,code,kind,issuer,indexer,rate::text,issued_on,maturity_date,liquidity,created_at"
)
_MOVEMENT_COLUMNS = (
    "id,paper_id,kind,movement_date,quantity::text,unit_price::text,amount::text,source,"
    "fingerprint,import_batch_id,idempotency_key,created_at"
)
_REPORT_COLUMNS = "import_batch_id,paper_id,reported_on,quantity::text,value::text"
_WITH_CODE = ",fixed_income_papers(code)"


class FixedIncomeRepository(BaseRepository):
    _PAPERS = "fixed_income_papers"
    _MOVEMENTS = "fixed_income_movements"
    _REPORTS = "fixed_income_reports"

    def papers(self, portfolio_id: str) -> list[Paper]:
        return [_to_paper(row) for row in self._rows(self._PAPERS, _PAPER_COLUMNS, portfolio_id)]

    def movements(self, portfolio_id: str) -> list[PaperMovement]:
        """Every movement, oldest first."""
        rows = self._rows(self._MOVEMENTS, _MOVEMENT_COLUMNS + _WITH_CODE, portfolio_id)
        return sorted(map(_to_movement, rows), key=lambda m: (m.movement_date, m.created_at))

    def reports(self, portfolio_id: str) -> list[ReportedValue]:
        """Values B3 informed, in any order."""
        rows = self._rows(
            self._REPORTS,
            _REPORT_COLUMNS + _WITH_CODE,
            portfolio_id,
            key="import_batch_id,paper_id",
        )
        return [
            ReportedValue(
                code=row["fixed_income_papers"]["code"],
                reported_on=date.fromisoformat(row["reported_on"]),
                quantity=Decimal(row["quantity"]),
                value=Decimal(row["value"]),
            )
            for row in rows
        ]

    def add_paper(self, portfolio_id: str, paper: Paper, application: PaperMovement) -> str:
        """Store a paper and its first application in one transaction.

        Returns:
            Id of the paper. The same ``idempotency_key`` gives back the same paper.
        """
        parameters = {
            "p_portfolio_id": portfolio_id,
            "p_paper": {"code": paper.code, "kind": paper.kind, **_terms(paper)},
            "p_movement": {
                **_editable(application),
                "idempotency_key": application.idempotency_key,
            },
        }
        return self.supabase.rpc("add_fixed_income", parameters).execute().data

    def update_paper(self, portfolio_id: str, paper: Paper) -> None:
        self._one(self._PAPERS, portfolio_id, paper.id, _terms(paper))

    def delete_paper(self, portfolio_id: str, paper_id: str) -> bool:
        """Tell whether there was something to delete."""
        return self._delete(self._PAPERS, portfolio_id, paper_id)

    def add_movement(self, portfolio_id: str, paper_id: str, movement: PaperMovement) -> str:
        """Store one movement typed by the person.

        Raises:
            APIError: With ``UNIQUE_VIOLATION`` when its key was already used in the portfolio.
        """
        row = {
            "portfolio_id": portfolio_id,
            "paper_id": paper_id,
            "source": movement.source,
            "idempotency_key": movement.idempotency_key,
            **_editable(movement),
        }
        return self.supabase.table(self._MOVEMENTS).insert(row).execute().data[0]["id"]

    def update_movement(self, portfolio_id: str, movement: PaperMovement) -> None:
        self._one(self._MOVEMENTS, portfolio_id, movement.id, _editable(movement))

    def delete_movement(self, portfolio_id: str, movement_id: str) -> bool:
        """Tell whether there was something to delete."""
        return self._delete(self._MOVEMENTS, portfolio_id, movement_id)

    def count(self) -> int:
        """Papers of every portfolio of the person."""
        query = self.supabase.table(self._PAPERS).select("id", count="exact").limit(1)
        return query.execute().count or 0

    def export(self) -> dict[str, list[dict]]:
        """Everything the person has in these tables, as stored."""
        return {
            table: self._fetch_all(
                lambda table=table, columns=columns, key=key: (
                    self.supabase.table(table).select("portfolio_id," + columns).order(key)
                )
            )
            for table, columns, key in (
                (self._PAPERS, _PAPER_COLUMNS, "id"),
                (self._MOVEMENTS, _MOVEMENT_COLUMNS, "id"),
                # As duas colunas da chave: empate entre páginas repetiria e perderia linhas.
                (self._REPORTS, _REPORT_COLUMNS, "import_batch_id,paper_id"),
            )
        }

    def _rows(self, table: str, columns: str, portfolio_id: str, key: str = "id") -> list[dict]:
        return self._fetch_all(
            lambda: (
                self.supabase.table(table)
                .select(columns)
                .eq("portfolio_id", portfolio_id)
                .order(key)
            )
        )

    def _one(self, table: str, portfolio_id: str, row_id: str, values: dict) -> None:
        query = self.supabase.table(table).update(values)
        query.eq("portfolio_id", portfolio_id).eq("id", row_id).execute()

    def _delete(self, table: str, portfolio_id: str, row_id: str) -> bool:
        query = self.supabase.table(table).delete()
        return bool(query.eq("portfolio_id", portfolio_id).eq("id", row_id).execute().data)


def imported_rows(plan) -> dict:
    """The fixed income of an import, in the format of ``import_b3_reports``.

    Args:
        plan: A ``FixedIncomePlan``.
    """
    return {
        "papers": [
            {"code": paper.code, "kind": paper.kind, **_terms(paper)}
            for paper in plan.papers.values()
        ],
        "movements": [
            {
                "code": movement.code,
                "source": movement.source,
                "fingerprint": movement.fingerprint,
                **_editable(movement),
            }
            for movement in plan.new
        ],
        "matches": [
            {"id": movement_id, "fingerprint": fingerprint}
            for movement_id, fingerprint in plan.matches
        ],
        "reports": [
            {
                "code": report.code,
                "reported_on": report.reported_on.isoformat(),
                "quantity": str(report.quantity),
                "value": str(report.value),
            }
            for report in plan.reports
        ],
    }


def _terms(paper: Paper) -> dict:
    return {
        "issuer": paper.issuer,
        "indexer": paper.indexer,
        "rate": _text(paper.rate),
        "issued_on": _text(paper.issued_on),
        "maturity_date": _text(paper.maturity_date),
        "liquidity": paper.liquidity,
    }


def _editable(movement: PaperMovement) -> dict:
    return {
        "kind": movement.kind,
        "movement_date": movement.movement_date.isoformat(),
        "quantity": str(movement.quantity),
        "unit_price": movement.unit_price and f"{movement.unit_price:.8f}",
        "amount": _text(movement.amount),
    }


def _to_paper(row: dict) -> Paper:
    return Paper(
        id=row["id"],
        code=row["code"],
        kind=PaperKind(row["kind"]),
        issuer=row["issuer"],
        indexer=row["indexer"] and Indexer(row["indexer"]),
        rate=_decimal(row["rate"]),
        issued_on=_date(row["issued_on"]),
        maturity_date=_date(row["maturity_date"]),
        liquidity=row["liquidity"],
    )


def _to_movement(row: dict) -> PaperMovement:
    return PaperMovement(
        id=row["id"],
        code=row["fixed_income_papers"]["code"],
        kind=MovementKind(row["kind"]),
        movement_date=date.fromisoformat(row["movement_date"]),
        quantity=Decimal(row["quantity"]),
        unit_price=_decimal(row["unit_price"]),
        amount=_decimal(row["amount"]),
        source=row["source"],
        fingerprint=row["fingerprint"],
        idempotency_key=row["idempotency_key"],
        created_at=row["created_at"],
    )


def _text(value: object) -> str | None:
    return None if value is None else str(value)


def _decimal(value: str | None) -> Decimal | None:
    return None if value is None else Decimal(value)


def _date(value: str | None) -> date | None:
    return None if value is None else date.fromisoformat(value)
