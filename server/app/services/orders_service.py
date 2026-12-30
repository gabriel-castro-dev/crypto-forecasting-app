"""The order flow: summary, confirmation and what the person does afterwards."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.market_data.calendar import first_session_after, opening
from app.market_data.models import AssetClass, Market
from app.orders.executors import OrderExecutor, PreparedExecutor, SimulatedExecutor
from app.orders.models import ExecutorName, OrderDraft, OrderState, OrderType, Side
from app.orders.rules import DEFAULTS, broker_lots, cents, order_total, quantity_for, trade_costs
from app.portfolio.ledger import positions_at
from app.portfolio.models import Transaction, TransactionKind, TransactionSource
from app.repositories.assets_repository import AssetsRepository
from app.repositories.orders_repository import OrdersRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.schemas import orders as out
from app.services.asset_catalog import AssetCatalog
from app.services.portfolio_service import NotFoundError, PortfolioError, PortfolioService
from app.services.quotes import Quote, Quotes
from app.services.simulated_accounts import SimulatedAccounts, estimated_total

_BRASILIA = timezone(timedelta(hours=-3))
_MAX_VALIDITY = timedelta(days=90)
_REAL_PORTFOLIO = "Minha carteira"
_AWAITING_ANSWER = {OrderState.HANDED_OFF, OrderState.EXPIRED}


class OrdersService:
    def __init__(
        self,
        orders: OrdersRepository,
        portfolios: PortfolioRepository,
        assets: AssetsRepository,
        catalog: AssetCatalog,
        quotes: Quotes,
        accounts: SimulatedAccounts,
        portfolio_service: PortfolioService,
        now: datetime | None = None,
    ):
        self._orders = orders
        self._portfolios = portfolios
        self._assets = assets
        self._catalog = catalog
        self._quotes = quotes
        self._accounts = accounts
        self._portfolio_service = portfolio_service
        self._now = now or datetime.now(timezone.utc)

    # Resumo e confirmação

    def preview(self, payload: out.OrderPreviewIn) -> out.OrderPreviewOut:
        """The summary, with the reason when it cannot be confirmed."""
        asset, quote = self._find(payload.market, payload.symbol)
        real_id, held = self._real_holdings(payload)
        executor = self._executor(payload.executor, real_id, held)
        price = self._price(payload, quote)
        cost_pct = executor.cost_pct(payload.market)
        quantity = payload.quantity
        if quantity is None:
            costs_inside = cost_pct if payload.side is Side.BUY else Decimal(0)
            quantity = quantity_for(payload.amount, price, costs_inside, payload.market)
        draft, refusal = self._draft(payload, asset, quantity, executor)
        costs = trade_costs(quantity, price, cost_pct)
        total = order_total(draft.side, quantity, price, costs)
        review = executor.review(draft, total, self._now)
        before, after = self._weights(draft, total, held)
        lot_kind, lots = _lots(asset, quantity)
        return out.OrderPreviewOut(
            executor=payload.executor,
            market=payload.market,
            symbol=asset["symbol"],
            name=asset["name"],
            currency=asset["currency"],
            side=draft.side,
            order_type=draft.order_type,
            quantity=quantity,
            limit_price=draft.limit_price,
            valid_until=draft.valid_until,
            reference_price=quote and quote.price,
            reference_date=quote and quote.date,
            reference_at=quote and quote.at,
            cost_pct=cost_pct,
            estimated_costs=costs,
            total=total,
            available_quantity=review.available,
            executes_at=review.executes_at,
            balance_after=None if review.balance_after is None else cents(review.balance_after),
            broker_symbol=lots[0].symbol if lots else None,
            lot_kind=lot_kind,
            broker_lots=lots,
            weight_before_pct=before,
            weight_after_pct=after,
            refusal=refusal or review.refusal,
        )

    def place(self, payload: out.OrderIn) -> out.OrderDetailOut:
        """Store the confirmed order. Repeating the key gives back the same one.

        Raises:
            PortfolioError: When the summary would show a refusal.
        """
        key = str(payload.idempotency_key)
        repeated = self._orders.find_id_by_key(key)
        if repeated:
            return self._same_order(repeated, payload)
        asset, quote = self._find(payload.market, payload.symbol)
        real_id, held = self._real_holdings(payload)
        executor = self._executor(payload.executor, real_id, held)
        price = self._price(payload, quote)
        draft, refusal = self._draft(payload, asset, payload.quantity, executor)
        costs = trade_costs(draft.quantity, price, executor.cost_pct(draft.market))
        total = order_total(draft.side, draft.quantity, price, costs)
        refusal = refusal or executor.review(draft, total, self._now).refusal
        if refusal:
            # O primeiro envio de um duplo clique pode ter acabado de gastar o saldo.
            repeated = self._orders.find_id_by_key(key)
            if repeated:
                return self._same_order(repeated, payload)
            raise PortfolioError(refusal)
        reference = quote.price if quote else price
        return self.get(executor.submit(key, draft, reference, costs))

    # Depois da confirmação

    def list_orders(
        self, states: list[OrderState] | None, executor: ExecutorName | None
    ) -> list[out.OrderOut]:
        rows = [
            row
            for row in self._orders.list_orders(executor)
            if not states or row["state"] in states
        ]
        assets = self._assets_of(rows)
        return [out.OrderOut(**self._describe(row, assets[row["asset_id"]])) for row in rows]

    def get(self, order_id: str) -> out.OrderDetailOut:
        row = self._require(order_id)
        asset = self._assets_of([row])[row["asset_id"]]
        return out.OrderDetailOut(
            **self._describe(row, asset),
            events=[out.OrderEventOut(**event) for event in self._orders.events(order_id)],
        )

    def cancel(self, order_id: str) -> out.OrderDetailOut:
        row = self._require(order_id)
        if (
            row["state"] == OrderState.PENDING
            and row["order_type"] == OrderType.MARKET
            and not row["cancel_requested_at"]
        ):
            market = Market(self._assets_of([row])[row["asset_id"]]["market"])
            opened_at = _first_open(market, row)
            if opened_at <= self._now:
                day = opened_at.astimezone(_BRASILIA)
                raise PortfolioError(
                    f"Não dá mais para cancelar: a ordem usa o preço de {day:%d/%m}, às "
                    f"{day:%H}h. O resultado aparece quando os preços chegarem."
                )
        self._orders.cancel(order_id)
        return self.get(order_id)

    def mark_executed(self, order_id: str, payload: out.OrderExecutedIn) -> out.OrderDetailOut:
        """The person executed it at the broker: only now the real portfolio changes."""
        row = self._require(order_id)
        if row["executor"] != ExecutorName.PREPARED:
            raise PortfolioError("Ordem simulada não é executada na corretora.")
        portfolio_id = row["portfolio_id"] or self._real_portfolio()
        if portfolio_id is None:
            portfolio_id = self._portfolios.get_or_create(_REAL_PORTFOLIO, "real")["id"]
        costs = payload.costs
        if costs is None:
            cost_pct = DEFAULTS[Market.B3].cost_pct
            costs = trade_costs(payload.quantity, payload.price, cost_pct)
        day = payload.date or self._now.astimezone(_BRASILIA).date()
        imported_id = None
        if row["state"] in _AWAITING_ANSWER:  # senão é repetição, e o banco responde
            entry = Transaction(
                asset_id=row["asset_id"],
                kind=TransactionKind(row["side"]),
                trade_date=day,
                quantity=payload.quantity,
                price=payload.price,
                costs=costs,
                source=TransactionSource.ORDER,
            )
            asset = self._assets_of([row])[row["asset_id"]]
            confirmed_on = datetime.fromisoformat(row["confirmed_at"]).astimezone(_BRASILIA).date()
            imported_id = self._portfolio_service.check_entry(
                portfolio_id,
                entry,
                asset,
                since=None if payload.is_another_trade else confirmed_on,
            )
        self._orders.mark_executed(
            order_id, portfolio_id, payload.quantity, payload.price, costs, day, imported_id
        )
        return self.get(order_id)

    def mark_not_executed(self, order_id: str) -> out.OrderDetailOut:
        self._require(order_id)
        self._orders.mark_not_executed(order_id)
        return self.get(order_id)

    # Partes

    def _find(self, market: Market, symbol: str) -> tuple[dict, Quote | None]:
        asset = self._catalog.find(market, symbol)
        if asset is None:
            raise NotFoundError(f"Não encontramos o código {symbol}.")
        if market is Market.CRYPTO:
            # O id existe só depois da primeira ordem deste ativo.
            asset = asset | (self._assets.find(market, symbol) or {})
        return asset, self._quotes.last(market, [asset]).get(symbol)

    def _executor(
        self, name: ExecutorName, real_id: str | None, held: dict[int, Decimal]
    ) -> OrderExecutor:
        if name is ExecutorName.SIMULATED:
            return SimulatedExecutor(self._orders, self._accounts)
        return PreparedExecutor(self._orders, real_id, held)

    def _real_portfolio(self) -> str | None:
        rows = self._portfolios.list_portfolios()
        return next((row["id"] for row in rows if row["kind"] == "real"), None)

    def _real_holdings(
        self, payload: out.OrderPreviewIn | out.OrderIn
    ) -> tuple[str | None, dict[int, Decimal]]:
        """Real portfolio of the person and its units; the portfolio holds only B3 assets."""
        portfolio_id = self._real_portfolio() if payload.market is Market.B3 else None
        if portfolio_id is None:
            return None, {}
        positions = positions_at(self._portfolios.transactions(portfolio_id))
        return portfolio_id, {i: p.quantity for i, p in positions.items() if p.quantity}

    @staticmethod
    def _price(payload: out.OrderPreviewIn | out.OrderIn, quote: Quote | None) -> Decimal:
        """Price of the estimate: the limit, or the last known one."""
        if payload.limit_price is not None:
            return payload.limit_price
        if quote is None:
            raise PortfolioError(
                f"Ainda não temos o preço de {payload.symbol}. Defina um limite para continuar."
            )
        return quote.price

    def _draft(
        self,
        payload: out.OrderPreviewIn | out.OrderIn,
        asset: dict,
        quantity: Decimal,
        executor: OrderExecutor,
    ) -> tuple[OrderDraft, str | None]:
        """The order with its validity, and why it is not valid."""
        market = payload.market
        valid_until = payload.valid_until or executor.market_order_validity(market, self._now)
        zone = _BRASILIA if market is Market.B3 else timezone.utc
        first, latest = (
            executor.first_session(market, self._now),
            self._now.astimezone(zone).date() + _MAX_VALIDITY,
        )
        refusal = None
        if market is Market.B3 and quantity != quantity.to_integral_value():
            refusal = "Informe uma quantidade inteira."
        elif not quantity:
            refusal = "Este valor não compra uma unidade. Aumente o valor."
        elif not first <= valid_until <= latest:
            refusal = f"A validade vai de {first:%d/%m/%Y} a {latest:%d/%m/%Y}."
        draft = OrderDraft(
            market=market,
            asset=asset,
            side=payload.side,
            order_type=payload.order_type,
            quantity=quantity,
            limit_price=payload.limit_price,
            valid_until=valid_until,
        )
        return draft, refusal

    def _weights(
        self, draft: OrderDraft, total: Decimal, held: dict[int, Decimal]
    ) -> tuple[Decimal | None, Decimal | None]:
        """Share of the asset in the real portfolio, before and after the order.

        The money of a purchase is new, and the money of a sale leaves.
        """
        if draft.market is not Market.B3 or not held:
            return None, None
        assets = {row["id"]: row for row in self._assets.find_by_ids(held)}
        quotes = self._quotes.last(Market.B3, assets.values())
        values = {
            asset_id: quantity * quotes[assets[asset_id]["symbol"]].price
            for asset_id, quantity in held.items()
            if assets[asset_id]["symbol"] in quotes
        }
        whole, part = sum(values.values()), values.get(draft.asset["id"], Decimal(0))
        if not whole:
            return None, None
        change = total if draft.side is Side.BUY else -min(total, part)
        after = whole + change
        return (
            round(part / whole * 100, 2),
            round((part + change) / after * 100, 2) if after else Decimal(0),
        )

    def _same_order(self, order_id: str, payload: out.OrderIn) -> out.OrderDetailOut:
        """The order already stored with this key, if the request is really the same."""
        row = self._require(order_id)
        asset = self._assets_of([row])[row["asset_id"]]
        stored = (
            *(asset["market"], asset["symbol"], row["executor"], row["side"], row["order_type"]),
            *(row["quantity"], row["limit_price"]),
        )
        sent = (
            *(payload.market, payload.symbol, payload.executor, payload.side, payload.order_type),
            *(payload.quantity, payload.limit_price),
        )
        same_validity = payload.valid_until in (None, _date(row["valid_until"]))
        if stored != sent or not same_validity:
            raise PortfolioError(
                "Esta confirmação já foi usada em outra ordem. Revise e envie de novo."
            )
        return self.get(order_id)

    def _require(self, order_id: str) -> dict:
        row = self._orders.find(order_id)
        if row is None:
            raise NotFoundError("Ordem não encontrada.")
        return row

    def _assets_of(self, rows: list[dict]) -> dict[int, dict]:
        ids = {row["asset_id"] for row in rows}
        return {asset["id"]: asset for asset in self._assets.find_by_ids(ids)}

    def _describe(self, row: dict, asset: dict) -> dict:
        state, prepared = OrderState(row["state"]), row["executor"] == ExecutorName.PREPARED
        executes_at = None
        if state is OrderState.PENDING:
            executes_at = _first_open(Market(asset["market"]), row)
        total = estimated_total(row)
        if row["executed_price"] is not None:
            total = order_total(
                row["side"], row["executed_quantity"], row["executed_price"], row["executed_costs"]
            )
        lot_kind, lots = _lots(asset, row["quantity"])
        waiting = state in (OrderState.PENDING, OrderState.HANDED_OFF)
        too_late = (
            executes_at is not None
            and executes_at <= self._now
            and row["order_type"] == OrderType.MARKET
        )
        return {
            **{name: row[name] for name in out.OrderOut.model_fields if name in row},
            **{
                name: asset[name]
                for name in ("market", "symbol", "name", "asset_class", "currency")
            },
            "executes_at": executes_at,
            "total": total,
            "broker_symbol": lots[0].symbol if lots else None,
            "lot_kind": lot_kind,
            "broker_lots": lots,
            "needs_answer": state is OrderState.HANDED_OFF
            or (prepared and state is OrderState.EXPIRED and row["answered_at"] is None),
            "can_cancel": waiting and not too_late and row["cancel_requested_at"] is None,
            "can_mark_executed": prepared and state in _AWAITING_ANSWER,
            "cancel_requested": waiting and row["cancel_requested_at"] is not None,
        }


def _first_open(market: Market, row: dict) -> datetime:
    return opening(market, first_session_after(market, datetime.fromisoformat(row["confirmed_at"])))


def _lots(asset: dict, quantity: Decimal) -> tuple[str | None, list[out.BrokerLotOut]]:
    if asset["asset_class"] == AssetClass.CRYPTO:
        return None, []
    kind, lots = broker_lots(asset, quantity)
    return kind, [out.BrokerLotOut(symbol=symbol, quantity=units) for symbol, units in lots]


def _date(value: str):
    return datetime.fromisoformat(value).date()
