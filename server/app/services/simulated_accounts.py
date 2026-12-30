"""Fictitious money of the person: one account per market, never added to the real one."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.market_data.models import Market
from app.orders.models import ExecutorName, OrderState, Side
from app.orders.rules import DEFAULTS, cents, order_total
from app.orders.simulation import cash_balance
from app.portfolio.ledger import Position, positions_at
from app.repositories.assets_repository import AssetsRepository
from app.repositories.orders_repository import OrdersRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.schemas import orders as out
from app.services.quotes import Quotes

_ZERO = Decimal(0)
CURRENCIES = {Market.B3: "BRL", Market.CRYPTO: "USDT"}


@dataclass(frozen=True, slots=True)
class SimulatedAccount:
    """An account before pricing what it holds.

    Attributes:
        portfolio_id: ``None`` until the first order: then only the defaults are known.
        cash: Money not invested, orders still waiting not discounted.
        reserved: Estimated total of the purchases still waiting.
    """

    market: Market
    initial_balance: Decimal
    cost_pct: Decimal
    portfolio_id: str | None = None
    created_at: datetime | None = None
    cash: Decimal = _ZERO
    reserved: Decimal = _ZERO
    positions: dict[int, Position] | None = None
    selling: dict[int, Decimal] | None = None

    @property
    def free_balance(self) -> Decimal:
        return self.cash - self.reserved

    def available(self, asset_id: int | None) -> Decimal:
        """Units not yet promised to another sale."""
        position = (self.positions or {}).get(asset_id, Position())
        return position.quantity - (self.selling or {}).get(asset_id, _ZERO)


class SimulatedAccounts:
    def __init__(
        self,
        orders: OrdersRepository,
        portfolios: PortfolioRepository,
        assets: AssetsRepository,
        quotes: Quotes,
    ):
        self._orders = orders
        self._portfolios = portfolios
        self._assets = assets
        self._quotes = quotes

    def open(self, market: Market) -> SimulatedAccount:
        """The account as it is now, or as it would start."""
        row = self._orders.accounts().get(market)
        if row is None:
            defaults = DEFAULTS[market]
            return SimulatedAccount(
                market, defaults.initial_balance, defaults.cost_pct, cash=defaults.initial_balance
            )
        waiting = [
            order
            for order in self._orders.list_orders(ExecutorName.SIMULATED)
            if order["state"] == OrderState.PENDING and order["portfolio_id"] == row["portfolio_id"]
        ]
        selling: dict[int, Decimal] = {}
        for order in waiting:
            if order["side"] == Side.SELL:
                selling[order["asset_id"]] = (
                    selling.get(order["asset_id"], _ZERO) + order["quantity"]
                )
        transactions = self._portfolios.transactions(row["portfolio_id"])
        return SimulatedAccount(
            market=market,
            initial_balance=row["initial_balance"],
            cost_pct=row["cost_pct"],
            portfolio_id=row["portfolio_id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            cash=cash_balance(row["initial_balance"], transactions),
            reserved=sum((estimated_total(o) for o in waiting if o["side"] == Side.BUY), _ZERO),
            positions={i: p for i, p in positions_at(transactions).items() if p.quantity},
            selling=selling,
        )

    def ensure(self, account: SimulatedAccount) -> None:
        """Create the account the first time it is needed."""
        if account.portfolio_id is None:
            self._orders.configure_account(
                account.market, account.initial_balance, account.cost_pct
            )

    def configure(self, market: Market, payload: out.SimulationIn) -> out.SimulationOut:
        balance, cost_pct = payload.initial_balance, payload.cost_pct
        if market not in self._orders.accounts():
            defaults = DEFAULTS[market]
            balance = defaults.initial_balance if balance is None else balance
            cost_pct = defaults.cost_pct if cost_pct is None else cost_pct
        self._orders.configure_account(market, balance, cost_pct)
        return self.describe(market)

    def describe(self, market: Market) -> out.SimulationOut:
        account = self.open(market)
        positions = account.positions or {}
        assets = {row["id"]: row for row in self._assets.find_by_ids(positions)}
        quotes = self._quotes.last(market, assets.values())
        rows, invested = [], _ZERO
        for asset_id, position in positions.items():
            asset = assets[asset_id]
            quote = quotes.get(asset["symbol"])
            # Sem preço ainda, vale o que foi pago: o resultado fica neutro.
            value = position.quantity * quote.price if quote else position.cost or _ZERO
            invested += value
            rows.append(_position_row(asset, position, quote and quote.price, value))
        return out.SimulationOut(
            market=market,
            currency=CURRENCIES[market],
            portfolio_id=account.portfolio_id,
            initial_balance=account.initial_balance,
            cost_pct=account.cost_pct,
            free_balance=cents(account.free_balance),
            reserved_balance=account.reserved,
            invested_value=cents(invested),
            result_pct=result_pct(account.cash + invested, account.initial_balance),
            start_date=account.created_at and account.created_at.date(),
            positions=sorted(rows, key=lambda row: (-row.value, row.symbol)),
        )

    def describe_all(self, markets: Collection[Market] = tuple(Market)) -> list[out.SimulationOut]:
        return [self.describe(market) for market in markets]


def estimated_total(order: dict) -> Decimal:
    """Money the order moves, costs included, at the price shown when it was confirmed."""
    price = order["limit_price"] or order["reference_price"]
    return order_total(order["side"], order["quantity"], price, order["estimated_costs"])


def result_pct(now: Decimal, initial: Decimal) -> Decimal:
    return round((now / initial - 1) * 100, 2)


def _position_row(
    asset: dict, position: Position, price: Decimal | None, value: Decimal
) -> out.SimulatedPositionOut:
    return out.SimulatedPositionOut(
        symbol=asset["symbol"],
        name=asset["name"],
        asset_class=asset["asset_class"],
        quantity=position.quantity,
        average_price=position.average_price,
        price=price,
        value=cents(value),
        result_pct=result_pct(value, position.cost) if position.cost else None,
    )
