"""The order flow with in-memory repositories. What only the database guarantees is in
``tests/database/test_orders_database.py``."""

from datetime import date, datetime, timezone
from decimal import Decimal as D
from uuid import UUID

import pytest

from app.market_data.models import Market
from app.portfolio.models import Transaction, TransactionKind
from app.schemas.orders import OrderExecutedIn, OrderIn, OrderPreviewIn, SimulationIn
from app.services.orders_service import OrdersService
from app.services.portfolio_service import NotFoundError, PortfolioError
from app.services.quotes import Quote
from app.services.simulated_accounts import SimulatedAccounts

# Quarta, 30/12/2026, 9h em Brasília: a bolsa abre às 10h. É o último pregão do ano.
NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
KEY = UUID("11111111-1111-1111-1111-111111111111")


def b3(asset_id, symbol, asset_class="stock"):
    return {
        "id": asset_id,
        "market": "b3",
        "symbol": symbol,
        "name": f"Empresa {symbol}",
        "asset_class": asset_class,
        "currency": "BRL",
    }


ETH = {
    "market": "crypto",
    "symbol": "ETHUSDT",
    "name": "ETHUSDT",
    "asset_class": "crypto",
    "currency": "USDT",
}
REGISTRY = [b3(1, "ITUB4"), b3(2, "KNCR11", "fii"), b3(3, "RARO3"), ETH | {"id": 9}]
QUOTES = {
    "ITUB4": Quote(D("38.42"), date(2026, 12, 29)),
    "KNCR11": Quote(D("100"), date(2026, 12, 29)),
    "ETHUSDT": Quote(D("2964.18"), date(2026, 12, 30), NOW),
}


def trade(asset_id, quantity, price="10", kind=TransactionKind.BUY):
    return Transaction(
        asset_id=asset_id,
        kind=kind,
        trade_date=date(2026, 12, 1),
        quantity=D(quantity),
        price=D(price),
    )


class FakeCatalog:
    def find(self, market, symbol):
        found = next((a for a in REGISTRY if a["symbol"] == symbol), None)
        return ETH if found and market is Market.CRYPTO else found


class FakeAssets:
    def find(self, _market, symbol):
        return next((a for a in REGISTRY if a["symbol"] == symbol), None)

    def find_by_ids(self, ids):
        return [a for a in REGISTRY if a["id"] in set(ids)]


class FakeQuotes:
    def last(self, _market, assets):
        return {a["symbol"]: QUOTES[a["symbol"]] for a in assets if a["symbol"] in QUOTES}


class FakePortfolios:
    def __init__(self, real=None, simulated=()):
        self.books = {"real": list(real or []), "sim": list(simulated)}
        self.has_real = real is not None

    def list_portfolios(self):
        simulated = [{"id": "sim", "kind": "simulated"}]
        return simulated + ([{"id": "real", "kind": "real"}] if self.has_real else [])

    def transactions(self, portfolio_id):
        return self.books[portfolio_id]

    def get_or_create(self, _name, _kind):
        self.has_real = True
        return {"id": "real"}


class FakeOrders:
    def __init__(self):
        self.rows, self.keys, self.configured, self.executed = [], {}, {}, []

    def accounts(self):
        return self.configured

    def configure_account(self, market, balance, cost_pct):
        self.configured[market] = {
            "portfolio_id": "sim",
            "initial_balance": balance,
            "cost_pct": cost_pct,
            "created_at": "2026-12-02T12:00:00+00:00",
        }

    def list_orders(self, executor=None):
        return [row for row in self.rows if executor in (None, row["executor"])]

    def find(self, order_id):
        return next((row for row in self.rows if row["id"] == order_id), None)

    def find_id_by_key(self, key):
        return self.keys.get(key)

    def events(self, _order_id):
        return [{"event": "confirmed", "at": NOW.isoformat()}]

    def place(self, key, executor, draft, reference_price, estimated_costs, portfolio_id=None):
        order_id = f"o{len(self.rows)}"
        self.keys[key] = order_id
        simulated = executor == "simulated"
        self.rows.append(
            {
                "id": order_id,
                "portfolio_id": "sim" if simulated else portfolio_id,
                "asset_id": draft.asset["id"],
                "executor": executor,
                "side": draft.side,
                "order_type": draft.order_type,
                "quantity": draft.quantity,
                "limit_price": draft.limit_price,
                "valid_until": draft.valid_until.isoformat(),
                "reference_price": reference_price,
                "estimated_costs": estimated_costs,
                "state": "pending" if simulated else "handed_off",
                "reject_reason": None,
                "confirmed_at": NOW.isoformat(),
                "cancel_requested_at": None,
                "answered_at": None,
                "executed_quantity": None,
                "executed_price": None,
                "executed_costs": None,
                "executed_on": None,
            }
        )
        return order_id

    def cancel(self, order_id):
        self.find(order_id)["state"] = "cancelled"

    def mark_executed(self, order_id, portfolio_id, quantity, price, costs, day, imported_id):
        self.executed.append((portfolio_id, quantity, price, costs, day, imported_id))


class FakePortfolioService:
    refusal = imported = since = None

    def check_entry(self, *_arguments, since):
        self.since = since
        if self.refusal:
            raise PortfolioError(self.refusal)
        return self.imported


class Flow:
    def __init__(self, real=None, simulated=(), now=NOW):
        self.orders, self.portfolios = FakeOrders(), FakePortfolios(real, simulated)
        self.accounts = SimulatedAccounts(self.orders, self.portfolios, FakeAssets(), FakeQuotes())
        self.portfolio_service = FakePortfolioService()
        self.now = now

    @property
    def service(self):
        return OrdersService(
            self.orders,
            self.portfolios,
            FakeAssets(),
            FakeCatalog(),
            FakeQuotes(),
            self.accounts,
            self.portfolio_service,
            now=self.now,
        )


def values(**changes):
    return {"executor": "simulated", "symbol": "ITUB4", "side": "buy", "quantity": 100} | changes


def preview(flow, **changes):
    return flow.service.preview(OrderPreviewIn(**values(**changes)))


def place(flow, key=KEY, **changes):
    return flow.service.place(OrderIn(idempotency_key=key, **values(**changes)))


LIMIT = {"order_type": "limit", "limit_price": "38", "valid_until": date(2027, 1, 8)}


def test_simulated_summary_of_the_mockup():
    """Total de R$ 3.843,15 do protótipo, e ITUB4 indo de 19,8% para 27,0% da carteira real."""
    flow = Flow(real=[trade(1, 200), trade(2, 312)])  # 7.684 de 38.884
    summary = preview(flow)
    assert (summary.estimated_costs, summary.total) == (1.15, 3843.15)
    assert summary.balance_after == 6156.85  # dos R$ 10.000 do começo
    assert (round(summary.weight_before_pct, 1), round(summary.weight_after_pct, 1)) == (19.8, 27.0)
    assert summary.executes_at == datetime(2026, 12, 30, 13, tzinfo=timezone.utc)
    assert (summary.reference_date, summary.refusal) == (date(2026, 12, 29), None)
    assert flow.orders.configured == {} and flow.orders.rows == []  # nada foi gravado


def test_prepared_summary_of_the_mockup():
    summary = preview(Flow(), executor="prepared", **LIMIT)
    assert (summary.estimated_costs, summary.total) == (1.14, 3801.14)
    assert (summary.executes_at, summary.balance_after) == (None, None)
    assert (summary.weight_before_pct, summary.weight_after_pct) == (None, None)
    assert (summary.broker_symbol, summary.lot_kind) == ("ITUB4", "standard")


def test_crypto_summary_of_the_mockup():
    summary = preview(Flow(), market="crypto", symbol="ETHUSDT", quantity="0.25")
    assert (summary.estimated_costs, summary.total) == (0.74, 741.79)
    assert (summary.balance_after, summary.currency) == (1258.21, "USDT")
    assert summary.executes_at == datetime(2026, 12, 31, tzinfo=timezone.utc)  # 21h
    assert (summary.lot_kind, summary.broker_symbol) == (None, None)


def test_amount_becomes_a_quantity():
    summary = preview(Flow(), quantity=None, amount=1000)
    assert (summary.quantity, summary.total) == (26, 999.22)
    assert "Aumente o valor" in preview(Flow(), quantity=None, amount=10).refusal


def test_missing_balance_is_the_same_text_in_the_summary_and_in_the_confirmation():
    flow = Flow()
    text = "Faltam R$ 1.529,46 de saldo simulado. Diminua a quantidade."
    assert preview(flow, quantity=300).refusal == text
    with pytest.raises(PortfolioError, match="Faltam R"):
        place(flow, quantity=300)
    assert flow.orders.rows == []


def test_waiting_orders_reserve_money_and_units():
    flow = Flow(simulated=[trade(2, 10, "100")])
    place(flow)
    assert preview(flow).balance_after == 1313.70  # 10.000 − 1.000 − 2 × 3.843,15
    place(flow, UUID(int=2), symbol="KNCR11", side="sell", quantity=7)
    summary = preview(flow, symbol="KNCR11", side="sell", quantity=4)
    assert summary.available_quantity == 3
    assert summary.refusal == "Você tem 3 KNCR11 na simulação. Informe até 3."


def test_sale_looks_at_the_portfolio_of_each_mode():
    flow = Flow(real=[trade(1, 200)])
    assert preview(flow, side="sell").refusal == "Você não tem ITUB4 na simulação."
    assert preview(flow, side="sell", executor="prepared").refusal is None
    summary = preview(flow, side="sell", executor="prepared", quantity=201)
    assert summary.refusal == "Você tem 200 ITUB4. Informe até 200."


def test_repeating_the_confirmation_gives_the_same_order():
    flow = Flow()
    first = place(flow, quantity=250)  # não haveria saldo para a segunda
    flow.now = NOW.replace(hour=20)
    assert place(flow, quantity=250).id == first.id
    assert len(flow.orders.rows) == 1
    with pytest.raises(PortfolioError, match="outra ordem"):
        place(flow, quantity=100)


def test_first_send_that_ends_during_the_second_is_not_a_refusal():
    flow = Flow()
    review = flow.accounts.open

    def first_send_ends(market):
        flow.accounts.open = review
        place(flow, quantity=250)
        return review(market)

    flow.accounts.open = first_send_ends
    assert place(flow, quantity=250).state == "pending"
    assert len(flow.orders.rows) == 1


@pytest.mark.parametrize(
    ("executor", "now", "valid_until", "refused"),
    [
        ("simulated", NOW, date(2026, 12, 30), False),
        # Às 11h, a simulação já depende do pregão seguinte, 04/01; a corretora ainda aceita hoje.
        ("simulated", NOW.replace(hour=14), date(2026, 12, 30), True),
        ("simulated", NOW.replace(hour=14), date(2027, 1, 4), False),
        ("prepared", NOW.replace(hour=14), date(2026, 12, 30), False),
        ("prepared", NOW.replace(hour=23), date(2026, 12, 30), True),
        ("prepared", NOW, date(2027, 3, 30), False),
        ("prepared", NOW, date(2027, 3, 31), True),
    ],
)
def test_validity_reaches_a_session(executor, now, valid_until, refused):
    summary = preview(
        Flow(now=now), executor=executor, **LIMIT | {"valid_until": valid_until, "quantity": 1}
    )
    assert bool(summary.refusal) is refused


def test_asset_without_a_price_accepts_only_a_limit():
    with pytest.raises(PortfolioError, match="Defina um limite"):
        preview(Flow(), symbol="RARO3")
    summary = preview(Flow(), symbol="RARO3", **LIMIT)
    assert (summary.reference_price, summary.total) == (None, 3801.14)
    with pytest.raises(NotFoundError):
        preview(Flow(), symbol="NADA3")


def test_cancel_after_the_open_is_refused_for_a_market_order():
    flow = Flow()
    order = place(flow)
    assert order.can_cancel
    flow.now = NOW.replace(hour=13)
    with pytest.raises(PortfolioError, match="30/12, às 10h"):
        flow.service.cancel(order.id)
    assert not flow.service.get(order.id).can_cancel
    flow.now = NOW
    assert flow.service.cancel(order.id).state == "cancelled"


def test_prepared_order_asks_until_it_is_answered():
    flow = Flow()
    order = place(flow, executor="prepared", quantity=150, **LIMIT)
    assert (order.state, order.needs_answer, order.executes_at) == ("handed_off", True, None)
    assert order.asset_class == "stock"
    assert [(lot.symbol, lot.quantity) for lot in order.broker_lots] == [
        ("ITUB4", 100),
        ("ITUB4F", 50),
    ]
    row = flow.orders.rows[0]
    row["state"] = "expired"
    assert flow.service.get(order.id).needs_answer
    row["answered_at"] = NOW.isoformat()
    answered = flow.service.get(order.id)
    assert (answered.needs_answer, answered.can_mark_executed) == (False, True)
    assert flow.service.list_orders(["pending"], None) == []


def test_marking_as_executed_creates_the_real_portfolio_when_there_is_none():
    flow = Flow()
    order = place(flow, executor="prepared", **LIMIT)
    flow.portfolio_service.imported = "t1"
    flow.service.mark_executed(order.id, OrderExecutedIn(quantity=100, price="37.90"))
    assert flow.orders.executed == [
        ("real", 100, D("37.90"), D("1.14"), date(2026, 12, 30), "t1"),
    ]


def test_marking_as_executed_looks_for_the_trade_since_the_confirmation():
    flow = Flow()
    order = place(flow, executor="prepared", **LIMIT)
    sent = {"quantity": 100, "price": "37.90"}
    flow.service.mark_executed(order.id, OrderExecutedIn(**sent))
    assert flow.portfolio_service.since == date(2026, 12, 30)
    flow.service.mark_executed(order.id, OrderExecutedIn(**sent, is_another_trade=True))
    assert flow.portfolio_service.since is None


def test_marking_as_executed_respects_the_portfolio_and_the_executor():
    flow = Flow()
    prepared = place(flow, executor="prepared", **LIMIT)
    simulated = place(flow, UUID(int=2))
    flow.portfolio_service.refusal = "Você tem 10 ITUB4. Informe até 10."
    sent = OrderExecutedIn(quantity=100, price=38)
    for order, reason in ((prepared, "Informe até 10"), (simulated, "simulada")):
        with pytest.raises(PortfolioError, match=reason):
            flow.service.mark_executed(order.id, sent)
    assert flow.orders.executed == []


def test_simulation_before_and_after_the_first_order():
    flow = Flow(simulated=[trade(2, 10, "90")])
    empty = flow.accounts.describe(Market.B3)
    assert (empty.portfolio_id, empty.free_balance, empty.result_pct) == (None, 10_000, 0)
    place(flow)
    simulation = flow.accounts.describe(Market.B3)
    assert simulation.free_balance == 5256.85  # 10.000 − 900 − 3.843,15
    assert (simulation.reserved_balance, simulation.invested_value) == (3843.15, 1000)
    assert (simulation.result_pct, simulation.start_date) == (1.0, date(2026, 12, 2))
    assert simulation.positions[0].result_pct == 11.11


def test_simulation_settings_keep_what_is_not_sent():
    flow = Flow()
    chosen = flow.accounts.configure(Market.CRYPTO, SimulationIn(initial_balance=500))
    assert (chosen.initial_balance, chosen.cost_pct, chosen.currency) == (500, 0.1, "USDT")
