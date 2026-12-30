"""Simulated portfolios as the job sees them: without knowing whose they are.

Only functions granted to ``service_role`` are used; the tables stay closed to the jobs.
"""

from collections.abc import Iterator
from datetime import date, datetime
from decimal import Decimal

from app.market_data.models import Market
from app.orders.models import PendingOrder, Side
from app.orders.simulation import Action, Closed, Filled, SimulatedBook
from app.repositories.base import BaseRepository
from app.repositories.portfolio_repository import to_transaction


class SimulationsRepository(BaseRepository):
    _PAGE_SIZE = 200

    def books(self, market: Market) -> Iterator[SimulatedBook]:
        """Every simulated portfolio of a market, with its orders still waiting."""
        after = None
        while True:
            arguments = {"p_market": market, "p_after": after, "p_limit": self._PAGE_SIZE}
            rows = self.supabase.rpc("simulated_books", arguments).execute().data
            yield from map(_to_book, rows)
            if len(rows) < self._PAGE_SIZE:
                return
            after = rows[-1]["portfolio_id"]

    def apply(self, portfolio_id: str, action: Action) -> bool:
        """Store one decision; ``False`` when it was already stored."""
        if isinstance(action, Closed):
            function = "settle_simulated_order"
            arguments = {
                "p_order_id": action.order_id,
                "p_state": action.state,
                "p_reason": action.reason,
            }
        elif isinstance(action, Filled):
            function = "settle_simulated_order"
            arguments = {
                "p_order_id": action.order.id,
                "p_state": "filled",
                "p_executed_at": action.bar.opens_at.isoformat(),
                "p_date": action.bar.trade_date.isoformat(),
                "p_price": str(action.price),
                "p_costs": str(action.costs),
            }
        else:
            entry = action.transaction
            function = "record_simulated_event"
            arguments = {
                "p_portfolio_id": portfolio_id,
                "p_asset_id": entry.asset_id,
                "p_kind": entry.kind,
                "p_date": entry.trade_date.isoformat(),
                "p_quantity": str(entry.quantity),
                "p_price": None if entry.price is None else str(entry.price),
                "p_amount": None if entry.amount is None else str(entry.amount),
                "p_fingerprint": entry.fingerprint,
            }
        return self.supabase.rpc(function, arguments).execute().data


def _to_book(row: dict) -> SimulatedBook:
    return SimulatedBook(
        portfolio_id=row["portfolio_id"],
        initial_balance=Decimal(row["initial_balance"]),
        cost_pct=Decimal(row["cost_pct"]),
        transactions=[to_transaction(entry) for entry in row["transactions"]],
        orders=[_to_order(order) for order in row["orders"]],
    )


def _to_order(row: dict) -> PendingOrder:
    cancelled = row["cancel_requested_at"]
    return PendingOrder(
        id=row["id"],
        asset_id=row["asset_id"],
        symbol=row["symbol"],
        side=Side(row["side"]),
        quantity=Decimal(row["quantity"]),
        limit_price=None if row["limit_price"] is None else Decimal(row["limit_price"]),
        valid_until=date.fromisoformat(row["valid_until"]),
        confirmed_at=datetime.fromisoformat(row["confirmed_at"]),
        cancel_requested_at=cancelled and datetime.fromisoformat(cancelled),
    )
