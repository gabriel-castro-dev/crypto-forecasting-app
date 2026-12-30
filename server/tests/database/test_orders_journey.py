"""Orders through the API, with the token of the person and the real database."""

import uuid
from datetime import datetime, timedelta, timezone

from test_portfolio_journey import api  # noqa: F401 - fixture

from app.market_data.calendar import closed_sessions
from app.repositories.portfolio_repository import PortfolioRepository

LIMIT = {"order_type": "limit", "limit_price": "30"}


def test_simulate_prepare_and_answer(database, api):  # noqa: F811
    client, _ = api
    last = closed_sessions(datetime.now(timezone.utc))[-1]
    database.sql(
        "insert into assets (market, symbol, name, asset_class) values "
        "('b3', 'TAEE11', 'Taesa', 'stock') on conflict do nothing;"
        "insert into daily_bars select id, d, 40, 41, 39, 40, 40, 100, 'teste' from assets, "
        f"(values ('{last}'::date)) v (d) where symbol = 'TAEE11' on conflict do nothing"
    )
    valid_until = str((datetime.now(timezone.utc) + timedelta(days=20)).date())
    base = {"symbol": "taee11", "side": "buy", "executor": "simulated"}

    b3, crypto = client.get("/api/v1/simulations").json()
    assert (b3["free_balance"], b3["portfolio_id"], crypto["currency"]) == (10_000, None, "USDT")
    summary = client.post("/api/v1/orders/preview", json=base | {"quantity": 100}).json()
    assert (summary["total"], summary["balance_after"]) == (4001.2, 5998.8)
    assert summary["reference_date"] == str(last)

    order = base | {"quantity": 100, "idempotency_key": str(uuid.uuid4())}
    placed = [client.post("/api/v1/orders", json=order) for _ in range(2)]
    assert [response.status_code for response in placed] == [201, 201], placed[0].text
    assert placed[0].json()["id"] == placed[1].json()["id"]
    assert [event["event"] for event in placed[0].json()["events"]] == ["confirmed", "pending"]
    refused = client.post(
        "/api/v1/orders", json=order | {"quantity": 200, "idempotency_key": str(uuid.uuid4())}
    )
    assert refused.status_code == 409 and "saldo simulado" in refused.json()["detail"]
    b3 = client.get("/api/v1/simulations").json()[0]
    assert (b3["free_balance"], b3["reserved_balance"]) == (5998.8, 4001.2)

    # A simulada não aparece entre as carteiras e não aceita lançamento à mão.
    assert client.get("/api/v1/portfolios").json() == []
    entry = {"symbol": "TAEE11", "kind": "buy", "quantity": 1, "price": 1}
    by_hand = client.post(f"/api/v1/portfolios/{b3['portfolio_id']}/transactions", json=entry)
    assert by_hand.status_code == 409 and "simulada" in by_hand.json()["detail"]
    assert client.get(f"/api/v1/portfolios/{b3['portfolio_id']}/summary").status_code == 200
    assert client.post("/api/v1/portfolios", json={"kind": "simulated"}).status_code == 422

    prepared = base | LIMIT | {"executor": "prepared", "valid_until": valid_until, "quantity": 50}
    first, second = (
        client.post("/api/v1/orders", json=prepared | {"idempotency_key": str(uuid.uuid4())}).json()
        for _ in range(2)
    )
    assert (first["broker_symbol"], first["needs_answer"]) == ("TAEE11F", True)
    sent = {"quantity": 50, "price": "29.90"}
    for _ in range(2):
        executed = client.post(f"/api/v1/orders/{first['id']}/executed", json=sent)
        assert (executed.status_code, executed.json()["state"]) == (200, "filled"), executed.text
    assert executed.json()["total"] == 1495.45
    (real,) = client.get("/api/v1/portfolios").json()
    summary = client.get(f"/api/v1/portfolios/{real['id']}/summary").json()
    assert [(p["symbol"], p["quantity"]) for p in summary["positions"]] == [("TAEE11", 50)]

    answered = client.post(f"/api/v1/orders/{second['id']}/not_executed").json()
    assert (answered["state"], answered["needs_answer"]) == ("cancelled", False)
    again = client.post(f"/api/v1/orders/{second['id']}/executed", json=sent)
    assert again.status_code == 409

    found = client.get("/api/v1/orders?state=filled&state=cancelled&executor=prepared").json()
    assert {order["id"] for order in found} == {first["id"], second["id"]}
    assert client.get(f"/api/v1/orders/{uuid.uuid4()}").status_code == 404


def test_order_and_the_file_of_the_broker_count_once(database):
    """A compra marcada como executada volta no arquivo da B3 e é reconhecida."""
    from datetime import date
    from decimal import Decimal as D

    from b3_files import movements, trade

    from app.market_data.calendar import settlement_date
    from app.orders.models import ExecutorName, OrderDraft, OrderType, Side
    from app.portfolio.b3_statement import read_statement
    from app.portfolio.importing import plan_import
    from app.repositories.orders_repository import OrdersRepository

    _, supabase = database.new_person()
    orders, portfolios = OrdersRepository(supabase), PortfolioRepository(supabase)
    real = portfolios.get_or_create("Minha carteira", "real")["id"]
    database.sql(
        "insert into assets (market, symbol, name, asset_class) values "
        "('b3', 'VIVT3', 'Vivo', 'stock') on conflict do nothing"
    )
    asset = supabase.table("assets").select("id").eq("symbol", "VIVT3").execute().data[0]["id"]
    today = datetime.now(timezone(timedelta(hours=-3))).date()
    draft = OrderDraft(
        market="b3",
        asset={"symbol": "VIVT3"},
        side=Side.BUY,
        order_type=OrderType.MARKET,
        quantity=D(20),
        limit_price=None,
        valid_until=today,
    )
    order = orders.place(str(uuid.uuid4()), ExecutorName.PREPARED, draft, D(30), D(0), real)
    orders.mark_executed(order, real, D(20), D(30), D(0), today)

    sessions = closed_sessions(datetime.now(timezone.utc))
    traded: date = today if today in sessions else sessions[-1]
    settled = settlement_date(traded)
    database.sql(
        f"update portfolio_transactions set trade_date = '{traded}' where asset_id = {asset}"
    )
    content = movements(trade(f"{settled:%d/%m/%Y}", "VIVT3", 20, 30.0))
    statement = read_statement("movimentacao.xlsx", content, settled)
    plan = plan_import([statement], portfolios.transactions(real), {"VIVT3": asset})
    assert (plan.new, plan.existing) == ([], 1)
