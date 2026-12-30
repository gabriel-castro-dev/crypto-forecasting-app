"""Isolation, limits, import and undo of the funds, against a real Postgres."""

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from b3_files import movements, trade
from inter_files import FUND, STOCK_ROWS, statement
from postgrest.exceptions import APIError
from test_portfolio_journey import api  # noqa: F401 - fixture

from app.market_data.models import FundQuote, ListedFund
from app.portfolio.fund_import import plan_fund_import
from app.portfolio.funds import FundMovement, FundMovementKind
from app.portfolio.inter_funds import read_fund_statement
from app.repositories.fund_quotes_repository import FundQuotesRepository
from app.repositories.funds_repository import FundsRepository, imported_funds
from app.repositories.portfolio_repository import PortfolioRepository

TODAY = date(2026, 4, 2)
CNPJ, OTHER = "11222333000181", "44555666000177"
TABLES = ("fund_movements", "fund_balances")
PDF = statement((FUND, STOCK_ROWS))


@pytest.fixture(scope="module")
def registry(database):
    repo = FundQuotesRepository(supabase=database.client("service_role"))
    repo.sync_registry(
        [
            ListedFund(
                CNPJ, "FUNDO FICTICIO EM AÇÕES RESPONSABILIDADE LIMITADA", "Ações", "stocks"
            ),
            ListedFund(OTHER, "CASA RENDA FIXA LONGO PRAZO", "Renda Fixa", "long_term"),
        ]
    )
    return repo


class Person:
    def __init__(self, database):
        self.sub, self.client = database.new_person()
        self.portfolios = PortfolioRepository(supabase=self.client)
        self.repo = FundsRepository(supabase=self.client)
        self.portfolio = self.portfolios.get_or_create("Minha carteira", "real")["id"]

    def upload(self):
        plan = plan_fund_import(
            [read_fund_statement("x.pdf", PDF, TODAY)],
            self.repo.movements(self.portfolio),
            self.repo.balances(self.portfolio),
            {FUND: CNPJ},
        )
        return plan, self.repo.save_import(self.portfolio, plan, 1)


@pytest.fixture
def ana(database, registry):
    person = Person(database)
    person.plan, person.saved = person.upload()
    return person


@pytest.fixture
def bruno(database, registry):
    return Person(database)


def refused(query, *codes):
    with pytest.raises(APIError) as error:
        query.execute()
    assert error.value.code in codes, error.value


def typed(**changes):
    entry = FundMovement(
        fund_name=FUND,
        cnpj=CNPJ,
        kind=FundMovementKind.APPLICATION,
        day=date(2026, 3, 3),
        gross=Decimal(200),
        is_manual=True,
    )
    return replace(entry, **changes)


def test_import_again_adds_nothing_and_undo_removes_everything(ana):
    assert ana.saved["imported"] == 2
    (batch,) = ana.portfolios.imports(ana.portfolio)
    assert (batch["reports"], batch["accepted"], batch["rejected"]) == (["funds"], 2, 1)
    stored = ana.repo.movements(ana.portfolio)
    assert [(m.units, m.quota, m.gross) for m in stored] == [
        (100, 2, 200),
        (40, Decimal("2.5"), 100),
    ]
    assert ana.repo.balances(ana.portfolio)[0].income_tax == 18
    again = plan_fund_import(
        [read_fund_statement("x.pdf", PDF, TODAY)],
        stored,
        ana.repo.balances(ana.portfolio),
        {FUND: CNPJ},
    )
    assert again.is_empty and again.existing == 2
    # Dois cliques calcularam a prévia antes de qualquer um gravar.
    assert ana.repo.save_import(ana.portfolio, ana.plan, 0)["imported"] == 0
    for batch in ana.portfolios.imports(ana.portfolio):
        assert ana.portfolios.delete_import(ana.portfolio, batch["id"])
    assert ana.repo.movements(ana.portfolio) == ana.repo.balances(ana.portfolio) == []


def test_undo_brings_back_the_entry_the_statement_replaced(bruno):
    entry = bruno.repo.add(bruno.portfolio, typed(), None)
    plan, saved = bruno.upload()
    assert plan.superseded == [entry.id]
    kept = {m.id: m.superseded for m in bruno.repo.movements(bruno.portfolio)}
    assert kept[entry.id] and len(kept) == 3
    bruno.portfolios.delete_import(bruno.portfolio, saved["batch_id"])
    (back,) = bruno.repo.movements(bruno.portfolio)
    assert (back.id, back.superseded) == (entry.id, False)
    assert bruno.repo.delete_typed(bruno.portfolio, entry.id)


def test_nobody_sees_or_changes_what_belongs_to_someone_else(ana, bruno):
    before = ana.repo.export()
    assert all(before[table] for table in TABLES)
    for table in TABLES:
        assert bruno.client.table(table).select("*").execute().data == []
        changed = bruno.client.table(table).update({"cnpj": None}).neq("fund_name", "x").execute()
        assert changed.data == []
    gone = bruno.client.table("fund_movements").delete().neq("fund_name", "x").execute()
    assert gone.data == []
    assert not bruno.repo.delete_typed(ana.portfolio, ana.repo.movements(ana.portfolio)[0].id)
    for portfolio, batch in (
        (ana.portfolio, None),
        (ana.portfolio, ana.saved["batch_id"]),
        (bruno.portfolio, ana.saved["batch_id"]),
    ):
        arguments = {"p_portfolio_id": portfolio, "p_batch_id": batch, "p_rejected": 0}
        with pytest.raises(APIError):
            bruno.client.rpc("import_funds", arguments | imported_funds(ana.plan)).execute()
    with pytest.raises(APIError) as error:
        bruno.repo.add(ana.portfolio, typed(), None)
    assert error.value.code == "23503"
    row = {
        **{"portfolio_id": bruno.portfolio, "fund_name": "x", "kind": "application"},
        **{"trade_date": "2026-03-03", "gross": 1},
    }
    refused(bruno.client.table("fund_movements").insert(row | {"user_id": ana.sub}), "42501")
    mine = bruno.repo.add(bruno.portfolio, typed(), None)
    steal = bruno.client.table("fund_movements").update({"superseded_by": ana.saved["batch_id"]})
    refused(steal.eq("id", mine.id), "23503")
    assert ana.repo.export() == before


def test_visitors_and_jobs(database, ana):
    for role in ("anon", "service_role"):
        client = database.client(role)
        for table in TABLES:
            refused(client.table(table).select("*"), "42501")
        with pytest.raises(APIError) as error:
            FundsRepository(supabase=client).save_import(ana.portfolio, ana.plan, 0)
        assert error.value.code == "42501"
    for table in ("investment_funds", "fund_quotes"):
        refused(database.client("anon").table(table).select("*"), "42501")
    refused(ana.client.rpc("held_funds", {}), "42501")
    refused(ana.client.table("fund_quotes").delete().neq("cnpj", "x"), "42501")
    refused(ana.client.table("investment_funds").update({"name": "x"}).neq("cnpj", "x"), "42501")


def test_job_learns_only_which_funds_are_held(registry, ana):
    assert registry.held() == {CNPJ: date(2026, 3, 1)}
    assert registry.quotes_since([CNPJ]) == {CNPJ: None}
    registry.set_quotes_since([CNPJ], date(2026, 3, 1))
    assert registry.quotes_since([CNPJ]) == {CNPJ: date(2026, 3, 1)}
    same = [ListedFund(OTHER, "CASA RENDA FIXA LONGO PRAZO", "Renda Fixa", "long_term")]
    assert registry.sync_registry(same) == 0
    quotes = [FundQuote(OTHER, "", date(2026, 1, 1 + i % 28), Decimal(i + 1)) for i in range(28)]
    assert registry.upsert_quotes(quotes) == registry.upsert_quotes(quotes) == 28
    (series,) = registry.quotes([OTHER], date(2026, 1, 20))[OTHER]
    assert (len(series.days), series.quotas[0]) == (9, 20)


def test_what_the_columns_refuse(bruno):
    row = {
        **{"portfolio_id": bruno.portfolio, "fund_name": "x", "kind": "application"},
        **{"trade_date": "2026-03-03", "gross": 1},
    }
    for wrong in (
        {"gross": -1},
        {"kind": "loan"},
        {"fund_name": "x" * 161},
        {"units": 1},
        {"fingerprint": "a" * 64},
        {"trade_date": "1900-01-01"},
    ):
        refused(bruno.client.table("fund_movements").insert(row | wrong), "23514")
    refused(bruno.client.table("fund_movements").insert(row | {"cnpj": "99999999999999"}), "23503")
    refused(bruno.client.table("fund_movements").insert([row] * 10_001), "PT409")


def test_deleting_the_account_leaves_nothing(database, ana):
    ana.portfolios.delete_account()
    for table in TABLES:
        assert database.sql(f"select count(*) from {table} where user_id = '{ana.sub}'") == "0"


def test_the_whole_journey_through_the_api(database, registry, api):  # noqa: F811
    client, sessions = api
    database.sql("delete from fund_quotes")
    base = f"/api/v1/portfolios/{client.post('/api/v1/portfolios', json={}).json()['id']}"
    assert client.get(f"{base}/funds").json()["funds"] == []

    pdf = ("files", ("extrato.pdf", PDF))
    unknown = ("files", ("outro.pdf", statement(("NOME SEM CADASTRO", STOCK_ROWS))))
    preview = client.post(f"{base}/imports/preview", files=[pdf, unknown])
    assert preview.status_code == 200, preview.text
    found = {fund["fund_name"]: fund for fund in preview.json()["funds"]}
    assert (found[FUND]["cnpj"], found[FUND]["new"], found[FUND]["gross"]) == (CNPJ, 2, 420)
    assert found["NOME SEM CADASTRO"]["cnpj"] is None
    assert client.get(f"{base}/funds").json()["funds"] == []  # a prévia não grava

    sheet = movements(trade(f"{sessions[-10]:%d/%m/%Y}", "ZZZZ3", 10, 5.0))
    files = [pdf, ("files", ("movimentacao.xlsx", sheet))]
    done = client.post(f"{base}/imports", files=files)
    assert done.status_code == 201, done.text
    assert done.json()["fund_movements"] == 2
    (batch,) = client.get(f"{base}/imports").json()
    assert set(batch["reports"]) == {"movements", "funds"}
    assert client.post(f"{base}/imports", files=files).json()["fund_movements"] == 0
    assert len(client.get(f"{base}/imports").json()) == 1

    body = client.get(f"{base}/funds").json()
    (fund,) = body["funds"]
    assert (fund["gross"], fund["net"], fund["quota_source"]) == (420, 402, "statement")
    assert body["totals"] == {
        **{"gross": 420, "invested": 300, "taxes": 18, "net": 402, "result": 120},
        "result_pct": 40,
    }
    registry.upsert_quotes(
        [
            FundQuote(CNPJ, "", date.fromisoformat(day), Decimal(quota))
            for day, quota in (
                *(("2026-03-02", "2"), ("2026-03-10", "2.5")),
                *(("2026-03-31", "3"), ("2026-04-01", "3.1")),
            )
        ]
    )
    (fund,) = client.get(f"{base}/funds").json()["funds"]
    assert (fund["gross"], fund["income_tax"], fund["quota_source"]) == (434, 20.1, "cvm")

    entry = {
        **{"fund_name": "FICTICIO", "amount": "50.00", "trade_date": "2026-04-01"},
        "idempotency_key": "33333333-3333-3333-3333-333333333333",
    }
    first, again = (client.post(f"{base}/funds/movements", json=entry) for _ in range(2))
    assert (first.status_code, again.json()) == (201, first.json())
    assert client.post(f"{base}/funds/movements", json=entry | {"amount": 51}).status_code == 409
    over = {"cnpj": "11.222.333/0001-81", "kind": "redemption", "amount": 9999}
    assert client.post(f"{base}/funds/movements", json=over).status_code == 409
    assert client.get(f"{base}/funds").json()["totals"]["invested"] == 350
    assert client.get("/api/v1/funds?search=ficticio").json()[0]["cnpj"] == CNPJ
    assert client.get("/api/v1/funds?search=11.222.333/0001-81").json()[0]["cnpj"] == CNPJ

    movement = f"{base}/funds/movements/{first.json()['id']}"
    assert [client.delete(movement).status_code for _ in range(2)] == [204, 404]
    answer = [{"fund_name": FUND, "cnpj": OTHER}]
    assert client.post(f"{base}/funds/identify", json=answer).json()["lines"] == 3
    assert client.delete(f"{base}/imports/{batch['id']}").status_code == 204
    assert client.get(f"{base}/funds").json()["funds"] == []

    from app.controllers.deps import get_rls_supabase

    _, stranger = database.new_person()
    client.app.dependency_overrides[get_rls_supabase] = lambda: stranger
    assert client.get(f"{base}/funds").status_code == 404
    assert client.post(f"{base}/funds/movements", json=entry).status_code == 404
