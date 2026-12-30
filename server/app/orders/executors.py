"""Who carries an order out. The flow is one; only this part changes (ADR-0011).

A new broker is a new ``OrderExecutor``: phases 7 and 8 add Binance and the local connector.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Protocol

from app.market_data.calendar import first_session_after, opening, session_open_or_next
from app.market_data.models import Market
from app.orders.models import ExecutorName, OrderDraft, Side
from app.orders.rules import DEFAULTS
from app.repositories.orders_repository import OrdersRepository
from app.services.simulated_accounts import SimulatedAccounts

# Ativo pouco negociado pode passar dias sem abertura.
_MARKET_ORDER_WAIT = timedelta(days=15)


@dataclass(frozen=True, slots=True)
class Review:
    """What depends on the executor in the summary the person confirms.

    Attributes:
        available: Units that can still be sold; ``None`` when unknown.
        refusal: Why it cannot be confirmed, written for the person.
    """

    available: Decimal | None
    executes_at: datetime | None = None
    balance_after: Decimal | None = None
    refusal: str | None = None


class OrderExecutor(Protocol):
    name: ExecutorName

    def cost_pct(self, market: Market) -> Decimal: ...

    def first_session(self, market: Market, now: datetime) -> date:
        """First session the order can execute in; the validity must reach it."""
        ...

    def market_order_validity(self, market: Market, now: datetime) -> date: ...

    def review(self, draft: OrderDraft, total: Decimal, now: datetime) -> Review: ...

    def submit(
        self, key: str, draft: OrderDraft, reference_price: Decimal, costs: Decimal
    ) -> str: ...


class SimulatedExecutor:
    """Fictitious money; the job executes it at the open after the confirmation."""

    name = ExecutorName.SIMULATED

    def __init__(self, orders: OrdersRepository, accounts: SimulatedAccounts):
        self._orders = orders
        self._accounts = accounts

    def cost_pct(self, market: Market) -> Decimal:
        account = self._orders.accounts().get(market)
        return account["cost_pct"] if account else DEFAULTS[market].cost_pct

    def first_session(self, market: Market, now: datetime) -> date:
        return first_session_after(market, now)

    def market_order_validity(self, market: Market, now: datetime) -> date:
        return first_session_after(market, now) + _MARKET_ORDER_WAIT

    def review(self, draft: OrderDraft, total: Decimal, now: datetime) -> Review:
        account = self._accounts.open(draft.market)
        available = account.available(draft.asset.get("id"))
        refusal = None
        if draft.side is Side.SELL:
            after = account.free_balance + total
            if draft.quantity > available:
                refusal = too_many_units(available, draft.asset["symbol"], simulated=True)
        else:
            after = account.free_balance - total
            if after < 0:
                money = money_text(-after, draft.market)
                refusal = f"Faltam {money} de saldo simulado. Diminua a quantidade."
        return Review(
            available=available,
            executes_at=opening(draft.market, first_session_after(draft.market, now)),
            balance_after=after,
            refusal=refusal,
        )

    def submit(self, key: str, draft: OrderDraft, reference_price: Decimal, costs: Decimal) -> str:
        self._accounts.ensure(self._accounts.open(draft.market))
        return self._orders.place(key, self.name, draft, reference_price, costs)


class PreparedExecutor:
    """The person types it at the broker and comes back to say whether it executed.

    Args:
        portfolio_id: Real portfolio of the person, ``None`` while there is none.
        held: Units of each asset in it.
    """

    name = ExecutorName.PREPARED

    def __init__(
        self, orders: OrdersRepository, portfolio_id: str | None, held: dict[int, Decimal]
    ):
        self._orders = orders
        self._portfolio_id = portfolio_id
        self._held = held

    def cost_pct(self, market: Market) -> Decimal:
        return DEFAULTS[market].cost_pct

    def first_session(self, market: Market, now: datetime) -> date:
        return session_open_or_next(now)

    def market_order_validity(self, market: Market, now: datetime) -> date:
        return session_open_or_next(now)

    def review(self, draft: OrderDraft, total: Decimal, now: datetime) -> Review:
        available = self._held.get(draft.asset["id"], Decimal(0))
        refusal = None
        if draft.side is Side.SELL and draft.quantity > available:
            refusal = too_many_units(available, draft.asset["symbol"])
        return Review(available=available, refusal=refusal)

    def submit(self, key: str, draft: OrderDraft, reference_price: Decimal, costs: Decimal) -> str:
        return self._orders.place(key, self.name, draft, reference_price, costs, self._portfolio_id)


def too_many_units(available: Decimal, symbol: str, simulated: bool = False) -> str:
    where = " na simulação" if simulated else ""
    if available <= 0:
        return f"Você não tem {symbol}{where}."
    units = f"{available.normalize():f}".replace(".", ",")
    return f"Você tem {units} {symbol}{where}. Informe até {units}."


def money_text(amount: Decimal, market: Market) -> str:
    text = f"{amount:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{'R$' if market is Market.B3 else 'US$'} {text}"
