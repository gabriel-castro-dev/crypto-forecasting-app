"""Reads and writes for the funds of a person. Every query runs with her token (RLS)."""

from collections.abc import Mapping
from datetime import date
from decimal import Decimal

from app.portfolio.fund_import import FundImportPlan
from app.portfolio.funds import FundBalance, FundMovement, FundMovementKind
from app.repositories.base import BaseRepository

# Como texto, o numeric chega sem passar por ponto flutuante.
_MONEY = "gross::text,iof::text,income_tax::text"
_MOVEMENT_COLUMNS = (
    f"id,portfolio_id,fund_name,cnpj,kind,trade_date,units::text,quota::text,{_MONEY},"
    "fingerprint,import_batch_id,superseded_by,idempotency_key,created_at"
)
_BALANCE_COLUMNS = (
    "import_batch_id,portfolio_id,fund_name,cnpj,balance_date,period_start,units::text,"
    f"quota::text,{_MONEY},net::text"
)


class FundsRepository(BaseRepository):
    _MOVEMENTS = "fund_movements"
    _BALANCES = "fund_balances"

    def movements(self, portfolio_id: str) -> list[FundMovement]:
        """Every movement, oldest first."""
        rows = self._fetch_all(
            lambda: (
                self.supabase.table(self._MOVEMENTS)
                .select(_MOVEMENT_COLUMNS)
                .eq("portfolio_id", portfolio_id)
                .order("trade_date")
                .order("id")
            )
        )
        return [_to_movement(row) for row in rows]

    def balances(self, portfolio_id: str) -> list[FundBalance]:
        rows = self._fetch_all(
            lambda: (
                self.supabase.table(self._BALANCES)
                .select(_BALANCE_COLUMNS)
                .eq("portfolio_id", portfolio_id)
                .order("balance_date")
                .order("import_batch_id")
                .order("fund_name")
            )
        )
        return [_to_balance(row) for row in rows]

    def add(
        self, portfolio_id: str, movement: FundMovement, idempotency_key: str | None
    ) -> FundMovement:
        """Store one entry typed by the person.

        Raises:
            APIError: With ``UNIQUE_VIOLATION`` when its key was already used in the portfolio.
        """
        row = {
            "portfolio_id": portfolio_id,
            "idempotency_key": idempotency_key,
            **_movement_row(movement),
        }
        return _to_movement(self.supabase.table(self._MOVEMENTS).insert(row).execute().data[0])

    def find_by_key(self, portfolio_id: str, idempotency_key: str) -> FundMovement | None:
        query = self.supabase.table(self._MOVEMENTS).select(_MOVEMENT_COLUMNS)
        rows = query.eq("portfolio_id", portfolio_id).eq("idempotency_key", idempotency_key)
        return next((_to_movement(row) for row in rows.execute().data), None)

    def delete_typed(self, portfolio_id: str, movement_id: str) -> bool:
        """Delete an entry typed by the person; tell whether there was one."""
        query = self.supabase.table(self._MOVEMENTS).delete().eq("portfolio_id", portfolio_id)
        return bool(query.eq("id", movement_id).is_("fingerprint", "null").execute().data)

    def save_import(self, portfolio_id: str, plan: FundImportPlan, rejected: int) -> dict:
        """Write an import that has only funds, in one database transaction.

        With a spreadsheet, it is ``PortfolioRepository.save_import`` that writes them all.

        Returns:
            ``batch_id`` and how many movements were ``imported``.
        """
        arguments = {
            "p_portfolio_id": portfolio_id,
            "p_batch_id": None,
            "p_rejected": rejected,
            **imported_funds(plan),
        }
        return self.supabase.rpc("import_funds", arguments).execute().data

    def identify(self, portfolio_id: str, cnpjs: Mapping[str, str]) -> int:
        """Tell which fund of CVM each name is.

        Returns:
            How many lines changed.
        """
        changed = 0
        for name, cnpj in cnpjs.items():
            for table in (self._MOVEMENTS, self._BALANCES):
                query = self.supabase.table(table).update({"cnpj": cnpj})
                changed += len(
                    query.eq("portfolio_id", portfolio_id).eq("fund_name", name).execute().data
                )
        return changed

    def count(self) -> int:
        """Movements of every portfolio of the person."""
        query = self.supabase.table(self._MOVEMENTS).select("id", count="exact").limit(1)
        return query.execute().count or 0

    def export(self) -> dict[str, list[dict]]:
        """Everything the person has in these tables, as stored."""
        return {
            table: self._fetch_all(
                lambda table=table, columns=columns, order=order: (
                    self.supabase.table(table).select(columns).order(order)
                )
            )
            for table, columns, order in (
                (self._MOVEMENTS, _MOVEMENT_COLUMNS, "id"),
                (self._BALANCES, _BALANCE_COLUMNS, "import_batch_id,fund_name,balance_date"),
            )
        }


def imported_funds(plan: FundImportPlan) -> dict:
    """The funds of an import, as arguments of ``import_funds`` and ``import_statements``."""
    return {
        "p_movements": [_movement_row(row) for row in plan.movements],
        "p_balances": [_balance_row(row) for row in plan.balances],
        "p_superseded": plan.superseded,
    }


def _movement_row(row: FundMovement) -> dict:
    return {
        "fund_name": row.fund_name,
        "cnpj": row.cnpj,
        "kind": row.kind.value,
        "trade_date": row.day.isoformat(),
        "units": _text(row.units),
        "quota": _text(row.quota),
        "gross": str(row.gross),
        "iof": str(row.iof),
        "income_tax": str(row.income_tax),
        "fingerprint": row.fingerprint,
    }


def _balance_row(row: FundBalance) -> dict:
    return {
        "fund_name": row.fund_name,
        "cnpj": row.cnpj,
        "balance_date": row.day.isoformat(),
        "period_start": row.period_start and row.period_start.isoformat(),
        **{
            name: str(getattr(row, name))
            for name in ("units", "quota", "gross", "iof", "income_tax", "net")
        },
    }


def _to_movement(row: dict) -> FundMovement:
    return FundMovement(
        id=row["id"],
        fund_name=row["fund_name"],
        cnpj=row["cnpj"],
        kind=FundMovementKind(row["kind"]),
        day=date.fromisoformat(row["trade_date"]),
        units=_decimal(row["units"]),
        quota=_decimal(row["quota"]),
        gross=Decimal(str(row["gross"])),
        iof=Decimal(str(row["iof"])),
        income_tax=Decimal(str(row["income_tax"])),
        is_manual=row["fingerprint"] is None,
        superseded=row["superseded_by"] is not None,
        fingerprint=row["fingerprint"],
    )


def _to_balance(row: dict) -> FundBalance:
    return FundBalance(
        fund_name=row["fund_name"],
        cnpj=row["cnpj"],
        day=date.fromisoformat(row["balance_date"]),
        period_start=row["period_start"] and date.fromisoformat(row["period_start"]),
        **{
            name: Decimal(row[name])
            for name in ("units", "quota", "gross", "iof", "income_tax", "net")
        },
    )


def _text(value: Decimal | None) -> str | None:
    return None if value is None else str(value)


def _decimal(value: object) -> Decimal | None:
    return None if value is None else Decimal(str(value))
