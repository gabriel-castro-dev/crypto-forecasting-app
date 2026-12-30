"""Wealth and bell with the real database: isolation, limits and number of reads."""

import os
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from postgrest.exceptions import APIError

from app.auth.verifier import UserClaims
from app.market_data.calendar import closed_sessions, session_after
from app.repositories.asset_forecasts_repository import (
    CENTERED_OUTSIDE_UNIVERSE,
    OUTSIDE_UNIVERSE,
    AssetForecastsRepository,
)
from app.repositories.notifications_repository import NotificationsRepository
from config import get_settings

KEY = "material_fact:" + "a" * 24


@pytest.fixture
def person(database):
    env = {"SUPABASE_URL": "https://local.supabase.co", "SUPABASE_PUBLISHABLE_KEY": "local"}
    with patch.dict(os.environ, env):
        get_settings.cache_clear()
        from app.controllers.deps import get_claims, get_rls_supabase
        from app.main import create_app

        sub, client = database.new_person()
        requests = []
        client.session.event_hooks["request"].append(lambda r: requests.append(r.url.path))
        app = create_app()
        app.dependency_overrides[get_claims] = lambda: UserClaims(sub=sub, role="authenticated")
        app.dependency_overrides[get_rls_supabase] = lambda: client
        yield TestClient(app), requests
    get_settings.cache_clear()


def test_reads_belong_to_each_person(database):
    (_, ana), (_, bruno) = database.new_person(), database.new_person()
    NotificationsRepository(ana).mark_read([KEY])
    NotificationsRepository(ana).mark_read([KEY, "maturity:b"])
    assert NotificationsRepository(ana).read_keys() == {KEY, "maturity:b"}
    assert NotificationsRepository(bruno).read_keys() == set()

    table = "notification_reads"
    assert bruno.table(table).delete().eq("key", KEY).execute().data == []
    assert len(NotificationsRepository(ana).export()[table]) == 2
    refused = [
        bruno.table(table).insert({"key": KEY, "user_id": "11111111-1111-1111-1111-111111111111"}),
        bruno.table(table).update({"read_at": "2020-01-01"}).eq("key", KEY),
        bruno.table(table).insert({"key": "PETR4 a R$ 40"}),
        database.client("anon").table(table).select("*"),
        database.client("service_role").table(table).select("*"),
    ]
    for query in refused:
        with pytest.raises(APIError) as error:
            query.execute()
        assert error.value.code in ("42501", "23514")


def test_reads_are_trimmed_and_go_away_with_the_account(database):
    sub, client = database.new_person()
    other, _ = database.new_person()
    database.sql(f"insert into notification_reads (user_id, key) values ('{other}', 'maturity:x')")
    repo = NotificationsRepository(client)
    repo.mark_read(["maturity:first"])
    repo.mark_read([f"maturity:{i}" for i in range(500)])
    keys = repo.read_keys()
    assert len(keys) == 500 and "maturity:first" not in keys
    client.rpc("delete_own_account", {}).execute()
    count = "select count(*) from notification_reads where user_id = "
    assert database.sql(f"{count}'{sub}'") == "0"
    assert database.sql(f"{count}'{other}'") == "1"


def test_wealth_and_bell_from_stored_data(database, person):
    client, requests = person
    sessions = closed_sessions(datetime.now(timezone.utc))
    last, target = sessions[-1], session_after(sessions[-1], 21)
    database.sql(
        "insert into assets (market, symbol, name, asset_class, is_active) values "
        "('b3', 'EXEM3', 'Exemplo', 'stock', true), ('b3', 'FORA11', 'Fora', 'etf', true) "
        "on conflict do nothing"
    )
    days = ",".join(f"('{day}'::date, {i})" for i, day in enumerate(sessions[-300:]))
    database.sql(
        "insert into daily_bars select a.id, d, p, p, p, p, p, 100, 'teste' "
        f"from (values {days}) v (d, i), lateral (select 20 + i * 0.1 + i % 3 as p) x, assets a "
        "where symbol in ('EXEM3', 'FORA11') on conflict do nothing"
    )
    run = f"'b3', '{last}', 'x', '{{}}'"
    database.sql(f"insert into asset_model_versions values ('teste', {run}) on conflict do nothing")

    def forecast(symbol, origin, until, horizon, volatility, model):
        return (
            "insert into asset_forecasts (asset_id, origin_date, horizon_sessions, target_date, "
            "origin_close, return_q10, return_q50, return_q90, range_model, range_is_fallback, "
            "volatility, usual_volatility, volatility_model, volatility_is_fallback, model_version) "
            f"select id, '{origin}', {horizon}, '{until}', 40, -0.1, 0, 0.1, '{model}', true, "
            f"{volatility}, 0.3, 'ewma', true, 'teste' from assets where symbol = '{symbol}' "
            "returning id;"
        )

    before = sessions[-4]
    database.sql(
        forecast("EXEM3", before, session_after(before, 21), 21, 0.3, "historical")
        + forecast("EXEM3", last, target, 21, 0.5, "historical")
        + forecast("FORA11", last, target, 21, 0.3, CENTERED_OUTSIDE_UNIVERSE)
        + forecast(
            "FORA11", before, session_after(before, 21), 21, 0.3, f"historical-{OUTSIDE_UNIVERSE}"
        )
    )
    ended = database.sql(
        forecast("EXEM3", sessions[-8], sessions[-3], 5, 0.3, "historical")
    ).splitlines()[0]
    database.sql(
        "insert into asset_forecast_outcomes (forecast_id, realized_return, realized_volatility, "
        f"relative_return, in_range) values ({ended}, 0.2, 0.3, 0.1, false)"
    )

    base = "/api/v1/portfolios"
    portfolio = client.post(base, json={"name": "Longo prazo"}).json()["id"]
    for symbol in ("EXEM3", "FORA11"):
        body = {
            "symbol": symbol,
            "kind": "buy",
            "quantity": "10",
            "price": "30",
            "trade_date": str(sessions[-60]),
        }
        assert client.post(f"{base}/{portfolio}/transactions", json=body).status_code == 201

    paper = {
        "kind": "cdb",
        "issuer": "Banco Exemplo",
        "indexer": "prefixed",
        "rate": "12",
        "amount": "1000",
        "applied_on": str(sessions[-60]),
        "maturity_date": str(sessions[-1] + timedelta(days=25)),
        "idempotency_key": str(uuid4()),
    }
    added = client.post(f"{base}/{portfolio}/fixed-income", json=paper)
    assert added.status_code == 201, added.text
    rates = ",".join(f"('CDI', '{day}', 0.05, 'teste')" for day in sessions[-70:])
    database.sql(
        "insert into benchmark_values (code, date, value, source) values "
        f"{rates} on conflict do nothing"
    )
    now = datetime.now(timezone.utc)
    items = ",".join(
        f"('{source}', 'news', 'b3', '{title}', 'https://exemplo.test/{source}/{i}', '{now}')"
        for i, (source, title) in enumerate(
            [
                ("infomoney", "Copom mantém Selic em 15%"),
                ("valor", "Copom decide manter Selic em 15%"),
                ("infomoney", "Exemplo SA abre fábrica"),
            ]
        )
    )
    database.sql(
        f"insert into news_items (source, kind, market, title, url, published_at) values {items};"
        "insert into news_item_assets select id, 'b3', 'EXEM3', 'name' from news_items "
        "where title like 'Exemplo SA%'"
    )

    requests.clear()
    response = client.get(f"{base}/{portfolio}/wealth")
    assert response.status_code == 200, response.text
    assert len(requests) == 15, requests  # 4 da renda fixa e 2 dos fundos
    wealth = response.json()
    assert wealth["name"] == "Longo prazo"
    assert wealth["months"][-1]["value"] == wealth["total"] > 0
    assert len(wealth["months"]) == 12
    year, day = wealth["year"], wealth["day"]
    joined = year["previous_value"] + year["contributions"] + year["earned"] - year["income"]
    assert joined == pytest.approx(year["value"], abs=0.001) and year["value"] == wealth["total"]
    assert year["cdi"]["earned"] > 0
    assert sum(i["change"] for i in day["items"]) == pytest.approx(day["change"], abs=0.001)
    assert {i["symbol"] for i in day["items"]} == {"EXEM3", "FORA11"}
    assert [(u["kind"], u["basis"], u["tax"]) for u in wealth["upcoming"]] == [
        ("maturity", "estimated", "deducted")
    ]
    for month in filter(lambda m: m["exists"], wealth["months"]):
        joined = month["previous_value"] + month["contributions"] + month["result"]
        assert joined == pytest.approx(month["value"], abs=0.001)
    # Também cobre o ativo de fora do universo.
    projection = wealth["projections"][0]
    assert (projection["covered_pct"], projection["target_date"]) == (100, str(target))
    assert projection["lower"] < projection["covered_value"] < projection["upper"]

    requests.clear()
    bell = client.get("/api/v1/notifications").json()
    assert len(requests) == 15, requests  # 4 da renda fixa
    assert {item["kind"] for item in bell["items"]} == {
        "maturity",
        "news",
        "out_of_range",
        "risk_change",
    }
    assert {i["label"] for i in bell["items"] if i["kind"] == "news"} == {"EXEM3", "Juros"}
    kinds = {item["key"]: item["kind"] for item in bell["items"]}
    assert [kinds[key] for key in bell["see_now"]] == ["maturity", "risk_change"]
    assert bell["unread_count"] == 5
    keys = [item["key"] for item in bell["items"]]
    assert client.post("/api/v1/notifications/read", json={"keys": keys}).status_code == 204
    assert client.get("/api/v1/notifications").json()["unread_count"] == 0

    other = TestClient(client.app)
    from app.controllers.deps import get_rls_supabase

    client.app.dependency_overrides[get_rls_supabase] = lambda: database.new_person()[1]
    assert other.get(f"{base}/{portfolio}/wealth").status_code == 404
    assert other.get("/api/v1/notifications").json()["items"] == []


def test_ranges_outside_the_universe_never_reach_the_scorecard(database):
    due = AssetForecastsRepository(database.client("service_role")).due_without_outcome(
        date(2020, 1, 1), date(2100, 1, 1)
    )
    outside = database.sql(
        f"select count(*) from asset_forecasts where range_model like '%{OUTSIDE_UNIVERSE}'"
    )
    ids = database.sql(
        f"select id from asset_forecasts where range_model like '%{OUTSIDE_UNIVERSE}'"
    ).splitlines()
    assert outside == "2" and due
    assert not {str(row["id"]) for row in due} & set(ids)
