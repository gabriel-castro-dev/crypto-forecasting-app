"""Isolation between people, limits and account deletion, against a real Postgres."""

import json
import uuid
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from b3_files import movements, position, trade
from postgrest.exceptions import APIError

from app.portfolio.b3_statement import read_statement
from app.portfolio.importing import plan_import
from app.portfolio.ledger import positions_at
from app.portfolio.models import Transaction, TransactionKind
from app.repositories.portfolio_repository import PortfolioRepository

TODAY = date(2026, 12, 30)
TABLES = ("portfolios", "import_batches", "portfolio_transactions", "portfolio_snapshots")
FILES = {
    "movimentacao.xlsx": movements(
        trade("11/12/2026", "WEGE3", 20, 45.8),
        trade("11/12/2026", "WEGE3", 20, 45.8),
        trade("11/12/2026", "ELET3", 40, 30.0),
        ("Credito", "04/12/2026", "Dividendo", "WEGE3 - WEG", 20, 0.84, 16.8),
    ),
    "posicao-2026-12-30.xlsx": position(WEGE3=50, ITUB4=10),
}


@pytest.fixture(scope="module")
def assets(database):
    database.sql(
        "insert into assets (market, symbol, name, asset_class, is_active) values "
        "('b3', 'WEGE3', 'WEG', 'stock', true), ('b3', 'ITUB4', 'Itaú', 'stock', false), "
        "('b3', 'AXIA3', 'Axia', 'stock', false), ('b3', 'PETR4', 'Petrobras', 'stock', false)"
    )
    rows = database.client("service_role").table("assets").select("id,symbol").execute().data
    return {row["symbol"]: row["id"] for row in rows}


class Person:
    def __init__(self, database, assets):
        self.sub, self.client = database.new_person()
        self.repo = PortfolioRepository(supabase=self.client)
        self.portfolio = self.repo.get_or_create("Minha carteira", "real")["id"]
        self._assets = assets

    def upload(self):
        statements = [read_statement(name, content, TODAY) for name, content in FILES.items()]
        plan = plan_import(statements, self.repo.transactions(self.portfolio), self._assets)
        return plan, self.repo.save_import(self.portfolio, plan, rejected=0)


@pytest.fixture
def ana(database, assets):
    person = Person(database, assets)
    person.plan, person.saved = person.upload()
    return person


@pytest.fixture
def bruno(database, assets):
    return Person(database, assets)


def refused(query, *codes):
    with pytest.raises(APIError) as error:
        query.execute()
    assert error.value.code in codes, error.value


def test_import_round_trip(ana, assets):
    assert ana.saved["imported"] == 5  # 2 compras, 1 provento, 1 abertura e 1 sem ativo
    transactions = ana.repo.transactions(ana.portfolio)
    held = {i: p.quantity for i, p in positions_at(transactions).items()}
    assert held == {assets["WEGE3"]: 40, assets["ITUB4"]: 10}
    assert {str(t.price) for t in transactions if t.kind == "buy"} == {"45.80000000", "30.00000000"}
    batch = ana.repo.imports(ana.portfolio)[0]
    assert batch["periods"] == [["2026-12-04", "2026-12-11"]]
    assert len(ana.repo.holdings(batch["id"])) == 2

    again, saved = ana.upload()
    assert (len(again.new), len(again.pending), saved["imported"]) == (0, 0, 0)

    assert ana.repo.resolve_symbols(ana.portfolio, {"ELET3": assets["AXIA3"]}) == 1
    assert positions_at(ana.repo.transactions(ana.portfolio))[assets["AXIA3"]].quantity == 40

    assert ana.repo.delete_import(ana.portfolio, ana.saved["batch_id"])
    assert ana.repo.transactions(ana.portfolio) == []


def test_same_import_sent_twice_writes_once(ana):
    # Os dois cliques calcularam a prévia antes de qualquer um gravar.
    second = ana.repo.save_import(ana.portfolio, ana.plan, rejected=0)
    assert second["imported"] == 0


def test_key_of_an_entry_is_unique_in_the_portfolio(ana, bruno, assets):
    entry = Transaction(
        asset_id=assets["WEGE3"],
        kind=TransactionKind.BUY,
        trade_date=date(2026, 12, 1),
        quantity=Decimal(10),
        price=Decimal(30),
        idempotency_key=str(uuid.uuid4()),
    )
    stored = ana.repo.add_transaction(ana.portfolio, entry)
    assert stored.idempotency_key == entry.idempotency_key
    with pytest.raises(APIError) as repeated:
        ana.repo.add_transaction(ana.portfolio, entry)
    assert repeated.value.code == "23505"
    # A chave de uma pessoa não atrapalha a de outra, e lançamento sem chave repete à vontade.
    bruno.repo.add_transaction(bruno.portfolio, entry)
    for _ in range(2):
        ana.repo.add_transaction(ana.portfolio, replace(entry, idempotency_key=None))


def test_creating_a_portfolio_twice_gives_the_same_one(ana):
    assert ana.repo.get_or_create("Minha carteira", "real")["id"] == ana.portfolio


def test_only_the_owner_renames_a_portfolio(ana, bruno):
    assert bruno.repo.rename(ana.portfolio, "Invadida") is None
    assert ana.repo.find(ana.portfolio)["name"] == "Minha carteira"

    renamed = ana.repo.rename(ana.portfolio, "Aposentadoria")
    assert (renamed["id"], renamed["name"]) == (ana.portfolio, "Aposentadoria")
    # O nome só não repete entre as carteiras da mesma pessoa.
    assert bruno.repo.rename(bruno.portfolio, "Aposentadoria")["name"] == "Aposentadoria"
    ana.repo.get_or_create("Viagem", "real")
    with pytest.raises(APIError) as repeated:
        ana.repo.rename(ana.portfolio, "Viagem")
    assert repeated.value.code == "23505"
    update = ana.client.table("portfolios").update({"kind": "simulated"})
    refused(update.eq("id", ana.portfolio), "42501")


def test_nobody_sees_or_changes_what_belongs_to_someone_else(ana, bruno, assets):
    for table in TABLES:
        assert ana.client.table(table).select("*").execute().data, table
        mine = bruno.client.table(table).select("*").execute().data
        assert {row["user_id"] for row in mine} <= {bruno.sub}, table

    before = ana.repo.export()
    update = {"portfolio_transactions": {"quantity": 1}, "portfolio_snapshots": {"asset_id": None}}
    for table, values in ({"portfolios": {"name": "x"}} | update).items():
        changed = bruno.client.table(table).update(values).neq("user_id", bruno.sub).execute()
        assert changed.data == [], table
    for table in TABLES[:3]:
        gone = bruno.client.table(table).delete().neq("user_id", bruno.sub).execute()
        assert gone.data == [], table
    assert not bruno.repo.delete_import(ana.portfolio, ana.saved["batch_id"])
    assert ana.repo.export() == before


def test_nobody_writes_inside_the_portfolio_of_someone_else(ana, bruno, assets):
    row = {
        "portfolio_id": ana.portfolio,
        "asset_id": assets["WEGE3"],
        "kind": "buy",
        "trade_date": "2026-12-01",
        "quantity": 1,
        "price": 1,
    }
    # A chave composta exige que a carteira seja da mesma pessoa do token.
    refused(bruno.client.table("portfolio_transactions").insert(row), "23503")
    batch = {"portfolio_id": ana.portfolio, "reports": [], "accepted": 0, "rejected": 0}
    refused(bruno.client.table("import_batches").insert(batch), "23503")
    mine = row | {"portfolio_id": bruno.portfolio}
    # Escrever em nome de outra pessoa nem chega ao RLS: a coluna não está nos grants.
    refused(
        bruno.client.table("portfolio_transactions").insert(mine | {"user_id": ana.sub}), "42501"
    )
    refused(bruno.client.table("portfolios").insert({"name": "x", "user_id": ana.sub}), "42501")
    refused(
        bruno.client.table("portfolio_transactions").insert(
            mine | {"import_batch_id": ana.saved["batch_id"]}
        ),
        "23503",
    )
    stored = bruno.client.table("portfolio_transactions").insert(mine).execute().data[0]
    move = bruno.client.table("portfolio_transactions").update({"portfolio_id": ana.portfolio})
    refused(move.eq("id", stored["id"]), "42501")
    with pytest.raises(APIError) as error:
        bruno.repo.save_import(ana.portfolio, ana.plan, rejected=0)
    assert error.value.code == "PT404"


def test_visitors_and_jobs_do_not_read_portfolios(database, ana):
    for role in ("anon", "service_role"):
        client = database.client(role)
        for table in TABLES:
            refused(client.table(table).select("*"), "42501")
        for function in ("delete_own_account", "asset_closes", "import_into_portfolio"):
            arguments = {
                "asset_closes": {"p_asset_ids": [1], "p_start": "2026-01-01"},
                "import_into_portfolio": {
                    "p_portfolio_id": ana.portfolio,
                    **{
                        f"p_{name}": [] for name in ("batch", "transactions", "matches", "snapshot")
                    },
                },
            }.get(function, {})
            refused(client.rpc(function, arguments), "42501")
    refused(ana.client.rpc("activate_held_assets", {}), "42501")


def test_job_activates_only_what_someone_holds(database, ana, assets):
    database.client("service_role").rpc("activate_held_assets", {}).execute()
    rows = database.client("service_role").table("assets").select("symbol,is_active").execute().data
    active = {row["symbol"]: row["is_active"] for row in rows}
    assert active["ITUB4"] and active["WEGE3"] and not active["PETR4"]
    assert database.client("service_role").rpc("activate_held_assets", {}).execute().data == 0


def test_limits_hold_even_without_the_api(bruno):
    names = [{"name": f"Carteira {i}"} for i in range(20)]
    refused(bruno.client.table("portfolios").insert(names), "PT409")
    assert len(bruno.repo.list_portfolios()) == 1
    row = {"portfolio_id": bruno.portfolio, "source_symbol": "WEGE3", "kind": "buy", "price": 1}
    rows = [row | {"trade_date": "2026-01-02", "quantity": 1}] * 30_001
    refused(bruno.client.table("portfolio_transactions").insert(rows), "PT409")
    for wrong in ({"source_symbol": "CPF 123.456"}, {"quantity": -1}, {"kind": "loan"}):
        bad = row | {"trade_date": "2026-01-02", "quantity": 1} | wrong
        refused(bruno.client.table("portfolio_transactions").insert(bad), "23514")


def test_closes_of_many_assets_come_in_one_answer(database, bruno, assets):
    from app.repositories.daily_bars_repository import DailyBarsRepository

    database.sql(
        "insert into daily_bars select {}, d, 10, 11, 9, 10.5, 10.4, 100, 'teste' from "
        "generate_series('2020-01-01'::date, '2026-12-30', '1 day') d".format(assets["PETR4"])
    )
    history = DailyBarsRepository(supabase=bruno.client).closes_by_asset
    bars = history([assets["PETR4"], assets["AXIA3"]], date(2021, 1, 1))
    assert len(bars[assets["PETR4"]]) == 2190  # o limite do PostgREST é de 1.000 linhas
    assert bars[assets["PETR4"]][0] == (date(2021, 1, 1), 10.5, 10.4)


def test_deleting_the_account_leaves_nothing_and_touches_nobody_else(database, ana, bruno):
    kept = bruno.repo.list_portfolios()
    ana.repo.delete_account()
    ana.repo.delete_account()  # repetir é seguro
    counts = "union all ".join(
        f"select '{table}', count(*) from {table} where user_id = '{ana.sub}' " for table in TABLES
    )
    rows = database.sql(
        f"{counts} union all select 'u', count(*) from auth.users where id = '{ana.sub}'"
    )
    assert [line.split("|")[1] for line in rows.splitlines()] == ["0"] * 5
    assert bruno.repo.list_portfolios() == kept
    # Com o token ainda válido, a pessoa apagada não consegue voltar a gravar.
    refused(ana.client.table("portfolios").insert({"name": "volta"}), "23503")


def test_nothing_stored_identifies_the_broker_or_the_document(database, ana):
    stored = json.dumps(ana.repo.export())
    for secret in ("987654", "FICTICIA", "00.000.000", "posicao-"):
        assert secret not in stored


def test_export_has_every_informed_quantity_once(database, bruno):
    """Mais de uma página de 1.000 linhas, com muitas linhas por importação."""
    database.sql(
        "with batches as (insert into import_batches "
        "(user_id, portfolio_id, reports, accepted, rejected) "
        f"select '{bruno.sub}', '{bruno.portfolio}', '{{position}}', 0, 0 "
        "from generate_series(1, 3) returning id) "
        "insert into portfolio_snapshots "
        "(import_batch_id, user_id, portfolio_id, source_symbol, quantity) "
        f"select id, '{bruno.sub}', '{bruno.portfolio}', 'AA' || lpad(n::text, 4, '0'), 1 "
        "from batches, generate_series(1, 900) n order by random()"
    )
    rows = bruno.repo.export()["portfolio_snapshots"]
    assert len({(row["import_batch_id"], row["source_symbol"]) for row in rows}) == 2700
