"""Orders and fictitious accounts of the signed-in person.

Reads go through RLS. Every write is a database function, which checks owner, state and
rules again: the person can reach them without this API.
"""

from datetime import date
from decimal import Decimal

from app.market_data.models import Market
from app.orders.models import ExecutorName, OrderDraft, OrderState
from app.repositories.base import BaseRepository

_NUMERIC = (
    "quantity",
    "limit_price",
    "reference_price",
    "estimated_costs",
    "executed_quantity",
    "executed_price",
    "executed_costs",
)
# Como texto, o numeric chega sem passar por ponto flutuante.
_ORDER_COLUMNS = (
    "id,portfolio_id,asset_id,executor,side,order_type,valid_until,state,reject_reason,"
    "confirmed_at,cancel_requested_at,answered_at,executed_on,"
    + ",".join(f"{name}::text" for name in _NUMERIC)
)
_ACCOUNT_COLUMNS = "portfolio_id,market,initial_balance::text,cost_pct::text,created_at"


class OrdersRepository(BaseRepository):
    _ORDERS = "orders"
    _EVENTS = "order_events"
    _ACCOUNTS = "simulated_accounts"
    _LIMITS = "trading_limits"

    def list_orders(self, executor: ExecutorName | None = None) -> list[dict]:
        """Orders, newest first, after expiring the prepared ones that ran out."""
        self.supabase.rpc("expire_prepared_orders", {}).execute()

        def build_query():
            query = self.supabase.table(self._ORDERS).select(_ORDER_COLUMNS)
            if executor is not None:
                query = query.eq("executor", executor)
            return query.order("confirmed_at", desc=True).order("id")

        return [_to_order(row) for row in self._fetch_all(build_query)]

    def awaiting_answer(self) -> list[dict]:
        """Prepared orders that ask if they were executed, oldest first, with ``asset``.

        In one read: the ones that ran out and were not expired yet still have the old state.
        """
        rows = (
            self.supabase.table(self._ORDERS)
            .select(f"{_ORDER_COLUMNS},asset:assets(symbol,asset_class)")
            .eq("executor", ExecutorName.PREPARED)
            .in_("state", [OrderState.HANDED_OFF, OrderState.EXPIRED])
            .is_("answered_at", "null")
            .order("confirmed_at")
            .order("id")
            .execute()
        ).data
        return [_to_order(row) for row in rows]

    def find(self, order_id: str) -> dict | None:
        self.supabase.rpc("expire_prepared_orders", {}).execute()
        rows = self.supabase.table(self._ORDERS).select(_ORDER_COLUMNS).eq("id", order_id)
        found = rows.execute().data
        return _to_order(found[0]) if found else None

    def events(self, order_id: str) -> list[dict]:
        """History of one order, oldest first."""
        query = self.supabase.table(self._EVENTS).select("event,at").eq("order_id", order_id)
        return query.order("id").execute().data

    def place(
        self,
        key: str,
        executor: ExecutorName,
        draft: OrderDraft,
        reference_price: Decimal,
        estimated_costs: Decimal,
        portfolio_id: str | None = None,
    ) -> str:
        """Store a confirmed order; repeating ``key`` gives the same one.

        Returns:
            The id of the order.
        """
        return self._call(
            "place_order",
            p_idempotency_key=key,
            p_executor=executor,
            p_market=draft.market,
            p_symbol=draft.asset["symbol"],
            p_side=draft.side,
            p_order_type=draft.order_type,
            p_quantity=str(draft.quantity),
            p_limit_price=None if draft.limit_price is None else str(draft.limit_price),
            p_valid_until=draft.valid_until.isoformat(),
            p_reference_price=str(reference_price),
            p_estimated_costs=str(estimated_costs),
            p_portfolio_id=portfolio_id,
        )["id"]

    def find_id_by_key(self, key: str) -> str | None:
        rows = self.supabase.table(self._ORDERS).select("id").eq("idempotency_key", key).execute()
        return rows.data[0]["id"] if rows.data else None

    def cancel(self, order_id: str) -> None:
        self._call("cancel_order", p_order_id=order_id)

    def mark_executed(
        self,
        order_id: str,
        portfolio_id: str,
        quantity: Decimal,
        price: Decimal,
        costs: Decimal,
        day: date,
        imported_id: str | None = None,
    ) -> None:
        """Close a prepared order and write its entry in the real portfolio, together.

        The entry takes the place of ``imported_id``, the row that an import had brought.
        """
        self._call(
            "mark_order_executed",
            p_order_id=order_id,
            p_quantity=str(quantity),
            p_price=str(price),
            p_costs=str(costs),
            p_date=day.isoformat(),
            p_portfolio_id=portfolio_id,
            p_imported_id=imported_id,
        )

    def mark_not_executed(self, order_id: str) -> None:
        self._call("mark_order_not_executed", p_order_id=order_id)

    def accounts(self) -> dict[Market, dict]:
        """Fictitious account of each market the person already simulated in."""
        rows = self.supabase.table(self._ACCOUNTS).select(_ACCOUNT_COLUMNS).execute().data
        return {
            Market(row["market"]): {
                **row,
                "initial_balance": Decimal(row["initial_balance"]),
                "cost_pct": Decimal(row["cost_pct"]),
            }
            for row in rows
        }

    def configure_account(
        self, market: Market, initial_balance: Decimal | None, cost_pct: Decimal | None
    ) -> None:
        """Create the fictitious account, or change what is not ``None``."""
        self._call(
            "configure_simulation",
            p_market=market,
            p_initial_balance=None if initial_balance is None else str(initial_balance),
            p_cost_pct=None if cost_pct is None else str(cost_pct),
        )

    def count(self) -> int:
        query = self.supabase.table(self._ORDERS).select("id", count="exact").limit(1)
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
                (self._ACCOUNTS, _ACCOUNT_COLUMNS, "market"),
                (self._ORDERS, "idempotency_key,transaction_id," + _ORDER_COLUMNS, "id"),
                (self._EVENTS, "id,order_id,event,at", "id"),
                (self._LIMITS, "*", "market"),
            )
        }

    def _call(self, function: str, **arguments) -> dict:
        return self.supabase.rpc(function, arguments).execute().data


def _to_order(row: dict) -> dict:
    return row | {name: row[name] and Decimal(row[name]) for name in _NUMERIC}
