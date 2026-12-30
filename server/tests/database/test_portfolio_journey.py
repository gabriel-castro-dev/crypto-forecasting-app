"""The whole journey through the API, with the token of the person and the real database."""

import os
from datetime import date, timedelta
from unittest.mock import patch

import pytest
from b3_files import movements, position, trade
from fastapi.testclient import TestClient

from app.auth.verifier import UserClaims
from app.market_data.calendar import closed_sessions, settlement_date
from config import get_settings


@pytest.fixture
def api(database):
    from datetime import datetime, timezone

    env = {"SUPABASE_URL": "https://local.supabase.co", "SUPABASE_PUBLISHABLE_KEY": "local"}
    with patch.dict(os.environ, env):
        get_settings.cache_clear()
        from app.controllers.deps import get_claims, get_rls_supabase
        from app.main import create_app

        sub, client = database.new_person()
        app = create_app()
        app.dependency_overrides[get_claims] = lambda: UserClaims(sub=sub, role="authenticated")
        app.dependency_overrides[get_rls_supabase] = lambda: client
        yield TestClient(app), closed_sessions(datetime.now(timezone.utc))
    get_settings.cache_clear()


def test_import_adjust_and_read_every_screen(database, api):
    client, sessions = api
    first, last = sessions[-100], sessions[-1]
    database.sql(
        "insert into assets (market, symbol, name, asset_class, sector) values "
        "('b3', 'BBAS3', 'Banco do Brasil', 'stock', 'Financeiro'), "
        "('b3', 'HGLG11', 'Pátria Log', 'fii', null) on conflict do nothing"
    )
    days = ",".join(f"('{day}'::date, {i})" for i, day in enumerate(sessions[-130:]))
    database.sql(
        "insert into daily_bars select a.id, d, p, p, p, p, p, 100, 'teste' "
        f"from (values {days}) v (d, i), lateral (select 20 + i * 0.1 + i % 3 as p) x, assets a "
        "where symbol in ('BBAS3', 'HGLG11') on conflict do nothing;"
        f"insert into benchmark_values select c, d, case c when 'CDI' then 0.05 else 100 + i end, 't' "
        f"from (values {days}) v (d, i), (values ('CDI'), ('IBOV')) b (c) on conflict do nothing"
    )
    base = "/api/v1/portfolios"
    assert client.get(base).json() == []
    portfolio = client.post(base, json={}).json()["id"]
    base = f"{base}/{portfolio}"

    def on(day: date) -> str:
        return f"{day:%d/%m/%Y}"

    files = [
        (
            "files",
            (
                "movimentacao.xlsx",
                movements(
                    trade(on(settlement_date(first)), "BBAS3", 100, 25.0),
                    trade(on(settlement_date(first)), "ELET3", 40, 30.0),
                    ("Credito", on(sessions[-20]), "Dividendo", "BBAS3 - BB", 100, 0.5, 50.0),
                ),
            ),
        ),
        ("files", (f"posicao-{last}.xlsx", position(BBAS3=120, HGLG11=10))),
    ]
    preview = client.post(f"{base}/imports/preview", files=files).json()
    assert (preview["new"], preview["existing"], preview["unrecognized"]) == (3, 0, 1)
    imported = client.post(f"{base}/imports", files=files)
    assert imported.status_code == 201, imported.text
    assert client.post(f"{base}/imports", files=files).json()["imported"] == 0

    summary = client.get(f"{base}/summary").json()
    assert {p["symbol"]: p["quantity"] for p in summary["positions"]} == {
        "BBAS3": 100,
        "HGLG11": 10,
    }
    assert summary["session_date"] == str(last)
    assert summary["open_issues"]["unrecognized"][0]["source_symbol"] == "ELET3"
    assert summary["open_issues"]["differences"][0]["reported_quantity"] == 120

    adjusted = client.post(f"{base}/differences/bbas3/adjust")
    assert (adjusted.status_code, adjusted.json()["quantity"]) == (201, 20)
    assert client.get(f"{base}/differences").json() == []
    solved = client.post(
        f"{base}/resolutions", json=[{"source_symbol": "ELET3", "symbol": "BBAS3"}]
    )
    assert solved.json() == {"transactions": 1}

    performance = client.get(f"{base}/performance?period=all").json()
    assert len(performance["points"]) == 101  # a base e 100 pregões
    assert performance["points"][0]["portfolio_pct"] == 0
    assert performance["income_received"] == 50
    income = client.get(f"{base}/income").json()
    assert (income["received"][0]["net_amount"], income["received"][0]["tax_status"]) == (
        50,
        "reported",
    )
    risk = client.get(f"{base}/risk").json()
    assert risk["positions_count"] == 2 and risk["daily_move_pct"] > 0

    assert client.get(f"{base}/signals").json() == []

    sale = {"symbol": "HGLG11", "kind": "sell", "quantity": 11, "price": 30}
    assert client.post(f"{base}/transactions", json=sale).status_code == 409
    added = client.post(f"{base}/transactions", json=sale | {"quantity": 4}).json()
    entry = f"{base}/transactions/{added['id']}"
    sales = client.get(f"{base}/sales-tax").json()
    # A Posição da B3 não traz o preço pago: a venda aparece, sem resultado.
    assert [(s["amount"], s["reason"]) for s in sales["months"][-1]["not_calculated"]] == [
        (120, "unknown_cost")
    ]
    assert client.get(f"{base}/summary").json()["has_sales"]
    assert client.put(entry, json=sale | {"quantity": 3}).json()["quantity"] == 3
    assert client.delete(entry).status_code == 204
    assert client.delete(entry).status_code == 404

    from app.controllers.deps import get_rls_supabase

    own = client.app.dependency_overrides[get_rls_supabase]
    _, stranger = database.new_person()
    client.app.dependency_overrides[get_rls_supabase] = lambda: stranger
    assert client.get(f"{base}/sales-tax").status_code == 404
    client.app.dependency_overrides[get_rls_supabase] = own

    batches = client.get(f"{base}/imports").json()
    assert client.delete(f"{base}/imports/{imported.json()['batch_id']}").status_code == 204
    assert len(client.get(f"{base}/imports").json()) == len(batches) - 1
    kinds = {row["kind"] for row in client.get(f"{base}/transactions").json()}
    assert kinds == {"adjustment"}
    assert client.get(f"{base}/summary").status_code == 200
    assert client.get(f"{base}/transactions?symbol=HGLG11").json() == []
    assert date.today() - last < timedelta(days=15)


def test_split_is_warned_until_the_person_enters_it(database, api):
    client, sessions = api
    bought, ex_date = sessions[-20], sessions[-5]
    database.sql(
        "insert into assets (market, symbol, name, asset_class) "
        "values ('b3', 'SPXI11', 'It Now S&P 500', 'etf');"
        "insert into asset_splits (asset_id, ex_date, kind, ratio, source) "
        f"select id, '{ex_date}', 'split', 8, 'teste' from assets where symbol = 'SPXI11'"
    )
    portfolio = client.post("/api/v1/portfolios", json={}).json()["id"]
    base = f"/api/v1/portfolios/{portfolio}"
    purchase = {
        "symbol": "SPXI11",
        "kind": "buy",
        "quantity": 10,
        "price": 400,
        "trade_date": str(bought),
        "idempotency_key": "22222222-2222-2222-2222-222222222222",
    }
    first, again = (client.post(f"{base}/transactions", json=purchase) for _ in range(2))
    assert (again.status_code, again.json()) == (201, first.json())
    changed = client.post(f"{base}/transactions", json=purchase | {"quantity": 11})
    assert changed.status_code == 409

    (issue,) = client.get(f"{base}/summary").json()["open_issues"]["missing_splits"]
    assert (issue["quantity_before"], issue["quantity_after"]) == (10, 80)
    entry = {
        "symbol": issue["symbol"],
        "kind": issue["kind"],
        "quantity": issue["entry_quantity"],
        "trade_date": issue["ex_date"],
    }
    assert client.post(f"{base}/transactions", json=entry).status_code == 201
    summary = client.get(f"{base}/summary").json()
    assert summary["open_issues"]["missing_splits"] == []
    assert [(p["quantity"], p["average_price"]) for p in summary["positions"]] == [(80, 50)]
