"""Reads and writes for portfolios. Every query runs as the signed-in person (RLS)."""

from collections.abc import Mapping
from datetime import date
from decimal import Decimal

from app.portfolio.fixed_income_import import FixedIncomePlan
from app.portfolio.fund_import import FundImportPlan
from app.portfolio.importing import ImportPlan
from app.portfolio.models import Transaction, TransactionKind, TransactionSource
from app.repositories.base import BaseRepository
from app.repositories.fixed_income_repository import imported_rows
from app.repositories.funds_repository import imported_funds

# Como texto, o numeric chega sem passar por ponto flutuante.
_TRANSACTION_COLUMNS = (
    "id,asset_id,source_symbol,kind,trade_date,quantity::text,price::text,costs::text,"
    "amount::text,source,fingerprint,matched_fingerprint,import_batch_id,idempotency_key,"
    "created_at"
)
_SNAPSHOT_COLUMNS = "source_symbol,asset_id,quantity::text"


class PortfolioRepository(BaseRepository):
    _PORTFOLIOS = "portfolios"
    _TRANSACTIONS = "portfolio_transactions"
    _BATCHES = "import_batches"
    _SNAPSHOTS = "portfolio_snapshots"

    def list_portfolios(self) -> list[dict]:
        return self.supabase.table(self._PORTFOLIOS).select("*").order("created_at").execute().data

    def find(self, portfolio_id: str) -> dict | None:
        rows = self.supabase.table(self._PORTFOLIOS).select("*").eq("id", portfolio_id).execute()
        return rows.data[0] if rows.data else None

    def get_or_create(self, name: str, kind: str) -> dict:
        """Portfolio with this name and kind; creating it twice gives the same one."""
        table = self.supabase.table(self._PORTFOLIOS)
        table.upsert(
            {"name": name, "kind": kind}, on_conflict="user_id,kind,name", ignore_duplicates=True
        ).execute()
        return (
            self.supabase.table(self._PORTFOLIOS)
            .select("*")
            .eq("name", name)
            .eq("kind", kind)
            .execute()
            .data[0]
        )

    def rename(self, portfolio_id: str, name: str) -> dict | None:
        """The real portfolio with its new name; ``None`` when the person does not have it.

        Raises:
            APIError: ``UNIQUE_VIOLATION`` when another portfolio of the person has the name.
        """
        rows = (
            self.supabase.table(self._PORTFOLIOS)
            .update({"name": name})
            .eq("id", portfolio_id)
            # O nome da simulada é do simulador.
            .eq("kind", "real")
            .execute()
        )
        return rows.data[0] if rows.data else None

    def transactions(self, portfolio_id: str) -> list[Transaction]:
        """Every transaction, oldest first."""
        rows = self._fetch_all(
            lambda: (
                self.supabase.table(self._TRANSACTIONS)
                .select(_TRANSACTION_COLUMNS)
                .eq("portfolio_id", portfolio_id)
                .order("trade_date")
                .order("created_at")
                .order("id")
            )
        )
        return [to_transaction(row) for row in rows]

    def add_transaction(self, portfolio_id: str, transaction: Transaction) -> Transaction:
        """Store one entry typed by the person.

        Raises:
            APIError: With ``UNIQUE_VIOLATION`` when its key was already used in the portfolio.
        """
        row = {
            "portfolio_id": portfolio_id,
            "source": transaction.source,
            "idempotency_key": transaction.idempotency_key,
            **_editable_values(transaction),
        }
        stored = self.supabase.table(self._TRANSACTIONS).insert(row).execute().data[0]
        return to_transaction(stored)

    def update_transaction(self, portfolio_id: str, transaction: Transaction) -> None:
        self._transaction(
            self.supabase.table(self._TRANSACTIONS).update(_editable_values(transaction)),
            portfolio_id,
            transaction.id,
        )

    def delete_transaction(self, portfolio_id: str, transaction_id: str) -> bool:
        """Tell whether there was something to delete."""
        return bool(
            self._transaction(
                self.supabase.table(self._TRANSACTIONS).delete(), portfolio_id, transaction_id
            )
        )

    @staticmethod
    def _transaction(query, portfolio_id: str, transaction_id: str) -> list[dict]:
        return query.eq("portfolio_id", portfolio_id).eq("id", transaction_id).execute().data

    def save_import(
        self,
        portfolio_id: str,
        plan: ImportPlan,
        rejected: int,
        funds: FundImportPlan | None = None,
    ) -> dict:
        """Write an import in one database transaction: all of it or nothing.

        Args:
            funds: What came in the fund statements sent together with the spreadsheet.

        Returns:
            ``batch_id``, how many transactions were ``imported`` and how many movements of
            ``fixed_income`` and ``funds``, when the import has them.
        """
        rows = [*plan.new, *plan.pending]
        fixed_income = plan.fixed_income
        batch = {
            "reports": plan.reports,
            "accepted": len(rows) + (len(fixed_income.new) if fixed_income else 0),
            "rejected": rejected,
            "periods": [[start.isoformat(), end.isoformat()] for start, end in plan.periods],
            "snapshot_date": plan.holdings_date and plan.holdings_date.isoformat(),
        }
        function = "import_into_portfolio"
        parameters = {
            "p_portfolio_id": portfolio_id,
            "p_batch": batch,
            "p_transactions": [_imported_row(row) for row in rows],
            "p_matches": [
                {"id": transaction_id, "fingerprint": fingerprint}
                for transaction_id, fingerprint in plan.matches
            ],
            "p_snapshot": [
                {
                    "source_symbol": symbol,
                    "asset_id": plan.assets.get(symbol),
                    "quantity": str(quantity),
                }
                for symbol, quantity in plan.holdings.items()
            ],
        }
        if fixed_income:
            function = "import_b3_reports"
            parameters["p_fixed_income"] = imported_rows(fixed_income)
        if funds:
            function = "import_statements"
            parameters["p_fixed_income"] = imported_rows(fixed_income or FixedIncomePlan())
            parameters |= imported_funds(funds)
        return self.supabase.rpc(function, parameters).execute().data

    def delete_import(self, portfolio_id: str, batch_id: str) -> bool:
        """Undo an import; its transactions and informed quantities go along."""
        query = self.supabase.table(self._BATCHES).delete()
        return bool(query.eq("portfolio_id", portfolio_id).eq("id", batch_id).execute().data)

    def imports(self, portfolio_id: str) -> list[dict]:
        """Imports of a portfolio, newest first."""
        return (
            self.supabase.table(self._BATCHES)
            .select("*")
            .eq("portfolio_id", portfolio_id)
            .order("created_at", desc=True)
            .execute()
            .data
        )

    def holdings(self, batch_id: str) -> list[dict]:
        """Quantities B3 informed in one import."""
        rows = self._fetch_all(
            lambda: (
                self.supabase.table(self._SNAPSHOTS)
                .select(_SNAPSHOT_COLUMNS)
                .eq("import_batch_id", batch_id)
                .order("source_symbol")
            )
        )
        return [{**row, "quantity": Decimal(row["quantity"])} for row in rows]

    def resolve_symbols(self, portfolio_id: str, resolutions: Mapping[str, int]) -> int:
        """Give an asset to what was imported with a symbol nobody knew.

        Returns:
            How many transactions gained an asset.
        """
        resolved = 0
        for symbol, asset_id in resolutions.items():
            for table in (self._SNAPSHOTS, self._TRANSACTIONS):
                rows = (
                    self.supabase.table(table)
                    .update({"asset_id": asset_id})
                    .eq("portfolio_id", portfolio_id)
                    .eq("source_symbol", symbol)
                    .is_("asset_id", "null")
                    .execute()
                    .data
                )
            resolved += len(rows)
        return resolved

    def count_transactions(self) -> int:
        """Transactions of every portfolio of the person."""
        query = self.supabase.table(self._TRANSACTIONS).select("id", count="exact").limit(1)
        return query.execute().count or 0

    def export(self) -> dict[str, list[dict]]:
        """Everything the person has in these tables, as stored."""
        return {
            table: self._fetch_all(
                lambda table=table, columns=columns, key=key: (
                    self.supabase.table(table).select(columns).order(key)
                )
            )
            for table, columns, key in (
                (self._PORTFOLIOS, "*", "id"),
                (self._TRANSACTIONS, "portfolio_id," + _TRANSACTION_COLUMNS, "id"),
                (self._BATCHES, "*", "id"),
                # As duas colunas da chave: empate entre páginas repetiria e perderia linhas.
                (
                    self._SNAPSHOTS,
                    "import_batch_id," + _SNAPSHOT_COLUMNS,
                    "import_batch_id,source_symbol",
                ),
            )
        }

    def delete_account(self) -> None:
        """Delete the signed-in person and, by cascade, every row of theirs."""
        self.supabase.rpc("delete_own_account", {}).execute()


def _editable_values(transaction: Transaction) -> dict:
    return {
        "asset_id": transaction.asset_id,
        "kind": transaction.kind,
        "trade_date": transaction.trade_date.isoformat(),
        "quantity": str(transaction.quantity),
        "price": _text(transaction.price),
        "costs": str(transaction.costs),
    }


def _imported_row(transaction: Transaction) -> dict:
    return {
        "asset_id": transaction.asset_id,
        "source_symbol": transaction.source_symbol,
        "kind": transaction.kind,
        "trade_date": transaction.trade_date.isoformat(),
        "quantity": str(transaction.quantity),
        "price": _text(transaction.price),
        "amount": _text(transaction.amount),
        "source": transaction.source,
        "fingerprint": transaction.fingerprint,
    }


def to_transaction(row: dict) -> Transaction:
    """Transaction from a row whose numeric columns were read as text."""
    return Transaction(
        id=row["id"],
        asset_id=row["asset_id"],
        source_symbol=row["source_symbol"],
        kind=TransactionKind(row["kind"]),
        trade_date=date.fromisoformat(row["trade_date"]),
        quantity=Decimal(str(row["quantity"])),
        price=_decimal(row["price"]),
        costs=Decimal(str(row["costs"])),
        amount=_decimal(row["amount"]),
        source=TransactionSource(row["source"]),
        fingerprint=row["fingerprint"],
        matched_fingerprint=row["matched_fingerprint"],
        # O job da simulação lê os lançamentos sem ela.
        idempotency_key=row.get("idempotency_key"),
        created_at=row["created_at"],
    )


def _text(value: Decimal | None) -> str | None:
    return None if value is None else str(value)


def _decimal(value: object) -> Decimal | None:
    return None if value is None else Decimal(str(value))
