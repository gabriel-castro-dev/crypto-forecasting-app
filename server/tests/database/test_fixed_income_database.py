"""Fixed income against a real Postgres: isolation, undo, limits and the routes. Fictitious data."""

import json
import os
import uuid
from datetime import date
from unittest.mock import patch

import pytest
from b3_files import movements, papers_position, trade, workbook
from fastapi.testclient import TestClient
from postgrest.exceptions import APIError

from app.auth.verifier import UserClaims
from app.repositories.fixed_income_repository import FixedIncomeRepository
from app.repositories.portfolio_repository import PortfolioRepository
from config import get_settings

TABLES = ("fixed_income_papers", "fixed_income_movements", "fixed_income_reports")
CDB, LCI = "CDB - CDB0000TEST", "LCI - 26X00000TEST"
FILE = movements(
    trade("11/12/2026", "RFTE3", 20, 45.8),
    ("Credito", "01/12/2026", "APLICAÇÃO", CDB, 50000, 0.01, 500),
    ("Credito", "01/12/2026", "APLICAÇÃO", LCI, 30000, 0.01, 300),
    ("Debito", "15/12/2026", "RESGATE ANTECIPADO/", f"{CDB} - BANCO X S/A", 20000, 0.01005011, 201),
    ("Credito", "01/12/2026", "Transferência", "RFTE3 - RENDA TESTE", 20, "-", "-"),
)
POSITION = workbook(
    {
        "Renda Fixa": papers_position(
            ("LCI - BANCO X", "BANCO X S/A", "26X00000TEST", "PREFIXADO", "01/12/2026",
             "01/12/2028", 30000, 303.0),
        )
    }
)  # fmt: skip


@pytest.fixture(scope="module", autouse=True)
def market(database):
    database.sql(
        "insert into assets (market, symbol, name, asset_class) values "
        "('b3', 'RFTE3', 'Teste', 'stock') on conflict do nothing;"
        "insert into benchmark_values select 'CDI', d, 0.05, 't' from "
        "generate_series('2026-12-01'::date, '2026-12-29', '1 day') d "
        "where extract(isodow from d) < 6 on conflict (code, date) do update set value = 0.05"
    )


class Person:
    """Someone signed in, with the API acting for them."""

    def __init__(self, database):
        from app.controllers.deps import get_claims, get_fixed_income_service, get_rls_supabase
        from app.main import create_app
        from app.services.fixed_income_service import FixedIncomeService

        self.sub, self.client = database.new_person()
        self.portfolios = PortfolioRepository(supabase=self.client)
        self.papers = FixedIncomeRepository(supabase=self.client)
        self.portfolio = self.portfolios.get_or_create("Minha carteira", "real")["id"]
        app = create_app()
        app.dependency_overrides[get_claims] = lambda: UserClaims(
            sub=self.sub, role="authenticated"
        )
        app.dependency_overrides[get_rls_supabase] = lambda: self.client
        from app.repositories.benchmarks_repository import BenchmarksRepository

        app.dependency_overrides[get_fixed_income_service] = lambda: FixedIncomeService(
            self.papers,
            self.portfolios,
            BenchmarksRepository(supabase=self.client),
            today=date(2026, 12, 29),
        )
        self.api = TestClient(app)
        self.base = f"/api/v1/portfolios/{self.portfolio}"
        self.url = f"{self.base}/fixed-income"

    def upload(self, content=FILE, name="movimentacao.xlsx", step=""):
        return self.api.post(f"{self.base}/imports{step}", files=[("files", (name, content))])

    def overview(self):
        answer = self.api.get(self.url)
        assert answer.status_code == 200, answer.text
        return answer.json()


@pytest.fixture
def people(database):
    env = {"SUPABASE_URL": "https://local.supabase.co", "SUPABASE_PUBLISHABLE_KEY": "local"}
    with patch.dict(os.environ, env):
        get_settings.cache_clear()
        yield Person(database), Person(database)
    get_settings.cache_clear()


def refused(query, *codes):
    with pytest.raises(APIError) as error:
        query.execute()
    assert error.value.code in codes, error.value


def by_code(overview):
    return {paper["code"]: paper for paper in overview["papers"]}


def test_import_value_repeat_and_undo(people):
    ana, _ = people
    preview = ana.upload(step="/preview").json()
    assert (preview["new"], preview["fixed_income"]["new"]) == (1, 3)
    assert preview["files"][0]["left_out"][0]["count"] == 1
    imported = ana.upload().json()
    assert (imported["imported"], imported["fixed_income_imported"]) == (1, 3)
    again = ana.upload().json()
    assert (again["batch_id"], again["fixed_income_imported"]) == (None, 0)

    overview = ana.overview()
    cdb, lci = by_code(overview)["CDB0000TEST"], by_code(overview)["26X00000TEST"]
    # O resgate de 15/12 rendeu 100% do CDI: 300 × 1,0005^20.
    assert (cdb["invested"], cdb["value"], cdb["basis"]) == (300, 303.01, "estimated")
    assert (cdb["observed_cdi_pct"], cdb["issuer"]) == (100.0, "BANCO X S/A")
    # 28 dias: IOF de 6% e IR de 22,5% sobre o resto.
    assert cdb["tax"] == {"iof": 0.18, "income_tax": 0.64, "net_value": 302.19}
    assert (lci["value"], lci["basis"], lci["cost_reason"]) == (300, "cost", "rate_unknown")
    assert overview["totals"] == {
        "value": 603.01,
        "invested": 600,
        "gain": 3.01,
        "estimated_tax": 0.82,
        "at_cost": 300,
        "at_cost_count": 1,
    }

    # A Posição traz o valor e o vencimento, sem repetir o papel.
    second = ana.upload(POSITION, "posicao-2026-12-29.xlsx").json()
    lci = by_code(ana.overview())["26X00000TEST"]
    assert (lci["value"], lci["basis"], lci["gain"]) == (303, "reported", 3)
    assert (lci["maturity_date"], lci["indexer"]) == ("2028-12-01", "prefixed")
    assert by_code(ana.overview())["CDB0000TEST"]["reported_quantity"] == 0

    # Desfazer a Posição não leva o papel que veio da Movimentação.
    assert ana.api.delete(f"{ana.base}/imports/{second['batch_id']}").status_code == 204
    assert by_code(ana.overview())["26X00000TEST"]["basis"] == "cost"
    assert ana.api.delete(f"{ana.base}/imports/{imported['batch_id']}").status_code == 204
    assert ana.overview()["papers"] == []
    assert ana.papers.papers(ana.portfolio) == []


def test_who_already_imported_the_shares_gains_the_fixed_income(people):
    ana, _ = people
    from app.portfolio.b3_statement import read_statement
    from app.portfolio.importing import plan_import

    statement = read_statement("movimentacao.xlsx", FILE, date(2026, 12, 30))
    assets = ana.client.table("assets").select("id").eq("symbol", "RFTE3").execute().data
    plan = plan_import([statement], [], {"RFTE3": assets[0]["id"]})
    assert ana.portfolios.save_import(ana.portfolio, plan, rejected=0)["imported"] == 1

    result = ana.upload().json()
    assert (result["imported"], result["existing"], result["fixed_income_imported"]) == (0, 1, 3)


def test_person_types_corrects_and_deletes(people):
    ana, _ = people
    key = str(uuid.uuid4())
    typed = {
        "kind": "cdb", "issuer": "Banco Y", "applied_on": "2026-12-01", "amount": 1000,
        "indexer": "cdi", "rate": 100, "maturity_date": "2028-12-01", "liquidity": "daily",
        "idempotency_key": key,
    }  # fmt: skip
    created = ana.api.post(ana.url, json=typed)
    assert created.status_code == 201, created.text
    paper = created.json()
    assert (paper["value"], paper["basis"], paper["name"]) == (1010.05, "estimated", "CDB Banco Y")
    assert ana.api.post(ana.url, json=typed).json()["id"] == paper["id"]
    assert len(ana.overview()["papers"]) == 1

    entry = f"{ana.url}/{paper['id']}"
    corrected = ana.api.put(entry, json={"issuer": "Banco Z", "indexer": "ipca", "rate": 6})
    assert (corrected.json()["value"], corrected.json()["cost_reason"]) == (
        1000,
        "index_not_available",
    )

    def move(**values):
        values = {"kind": "redemption", "movement_date": "2026-12-10"} | values
        return ana.api.post(f"{entry}/movements", json=values)

    assert move(amount=2000, quantity=1500, idempotency_key=str(uuid.uuid4())).status_code == 409
    key = str(uuid.uuid4())
    part = move(amount=402, quantity=400, idempotency_key=key)
    assert part.status_code == 201, part.text
    assert move(amount=402, quantity=400, idempotency_key=key).json()["id"] == part.json()["id"]
    assert ana.overview()["papers"][0]["invested"] == 600
    movement = f"{ana.url}/movements/{part.json()['id']}"
    change = {"kind": "redemption", "movement_date": "2026-12-10", "amount": 502, "quantity": 500}
    assert ana.api.put(movement, json=change).json()["amount"] == 502
    assert ana.overview()["papers"][0]["invested"] == 500
    # Sem quantidade, o resgate leva o que resta.
    rest = move(amount=510, movement_date="2026-12-20", idempotency_key=str(uuid.uuid4()))
    assert rest.json()["quantity"] == 500
    assert ana.overview()["papers"] == []
    assert len(ana.api.get(f"{ana.url}/movements").json()) == 3

    assert ana.api.delete(movement).status_code == 204
    assert ana.api.delete(movement).status_code == 404
    assert ana.api.delete(entry).status_code == 204
    assert ana.api.delete(entry).status_code == 404
    assert ana.api.get(f"{ana.url}/movements").json() == []


@pytest.mark.parametrize(
    "wrong",
    [
        {"rate": 1.1},  # 110% do CDI digitado como 1,1
        {"indexer": None},
        {"amount": 0},
        {"amount": 1e12},
        {"maturity_date": "2026-11-01"},
        {"kind": "treasury"},
        {"code": "<script>"},
        {"user_id": str(uuid.uuid4())},
    ],
)
def test_wrong_entries_are_refused_before_the_database(people, wrong):
    ana, _ = people
    entry = {
        "kind": "cdb", "applied_on": "2026-12-01", "amount": 1000, "indexer": "cdi",
        "rate": 100, "idempotency_key": str(uuid.uuid4()),
    }  # fmt: skip
    assert ana.api.post(ana.url, json=entry | wrong).status_code == 422


def test_same_code_twice_and_future_dates_are_refused(people):
    ana, _ = people
    entry = {"kind": "treasury", "code": "Tesouro Selic 2029", "amount": 100}
    first = entry | {"applied_on": "2026-12-01", "idempotency_key": str(uuid.uuid4())}
    assert ana.api.post(ana.url, json=first).json()["name"] == "Tesouro Selic 2029"
    second = ana.api.post(ana.url, json=first | {"idempotency_key": str(uuid.uuid4())})
    assert (second.status_code, "já está na carteira" in second.json()["detail"]) == (409, True)
    late = first | {"applied_on": "2026-12-30", "idempotency_key": str(uuid.uuid4())}
    assert ana.api.post(ana.url, json=late).status_code == 409


def test_nobody_sees_or_changes_what_belongs_to_someone_else(people):
    ana, bruno = people
    ana.upload()
    ana.upload(POSITION, "posicao-2026-12-29.xlsx")
    paper = ana.papers.papers(ana.portfolio)[0]
    movement = ana.papers.movements(ana.portfolio)[0]
    for table in TABLES:
        assert ana.client.table(table).select("*").execute().data
        assert bruno.client.table(table).select("*").execute().data == []
    theirs = f"/api/v1/portfolios/{ana.portfolio}/fixed-income"
    terms = {"issuer": "Meu"}
    change = {"kind": "redemption", "movement_date": "2026-12-20", "amount": 1}
    assert bruno.api.get(theirs).status_code == 404
    assert bruno.api.get(f"{theirs}/movements").status_code == 404
    assert bruno.api.put(f"{theirs}/{paper.id}", json=terms).status_code == 404
    assert bruno.api.put(f"{bruno.url}/{paper.id}", json=terms).status_code == 404
    assert bruno.api.delete(f"{bruno.url}/{paper.id}").status_code == 404
    assert bruno.api.put(f"{bruno.url}/movements/{movement.id}", json=change).status_code == 404
    assert bruno.api.delete(f"{bruno.url}/movements/{movement.id}").status_code == 404
    # Direto no PostgREST, sem a API.
    table = bruno.client.table
    assert table("fixed_income_papers").delete().eq("id", paper.id).execute().data == []
    assert len(ana.papers.papers(ana.portfolio)) == 2


def test_nobody_writes_inside_the_portfolio_of_someone_else(people):
    ana, bruno = people
    ana.upload()
    paper = ana.papers.papers(ana.portfolio)[0]
    new_paper = {"portfolio_id": ana.portfolio, "code": "CDB1111TEST", "kind": "cdb"}
    table = bruno.client.table
    refused(table("fixed_income_papers").insert(new_paper), "23503")
    own = {"portfolio_id": bruno.portfolio, "code": "CDB1111TEST", "kind": "cdb"}
    refused(table("fixed_income_papers").insert(own | {"user_id": ana.sub}), "42501")
    row = {"paper_id": paper.id, "kind": "application", "movement_date": "2026-12-01"}
    row |= {"quantity": 1, "amount": 1}
    for portfolio in (ana.portfolio, bruno.portfolio):
        query = table("fixed_income_movements").insert(row | {"portfolio_id": portfolio})
        refused(query, "23503")
    empty = {"papers": [], "movements": [], "matches": [], "reports": []}
    batch = {"reports": ["movements"], "accepted": 0, "rejected": 0, "periods": []}
    parameters = {"p_batch": batch, "p_transactions": [], "p_matches": [], "p_snapshot": []}
    parameters |= {"p_portfolio_id": ana.portfolio, "p_fixed_income": empty}
    refused(bruno.client.rpc("import_b3_reports", parameters), "PT404")
    typed = {"p_portfolio_id": ana.portfolio, "p_paper": {}, "p_movement": {}}
    refused(bruno.client.rpc("add_fixed_income", typed), "PT404")


def test_visitors_and_jobs_read_nothing(database, people):
    for role in ("anon", "service_role"):
        client = database.client(role)
        for table in TABLES:
            refused(client.table(table).select("*"), "42501")
        refused(client.rpc("add_fixed_income", {"p_portfolio_id": str(uuid.uuid4()),
                                                "p_paper": {}, "p_movement": {}}), "42501")  # fmt: skip


def test_limits_hold_even_without_the_api(people):
    ana, _ = people
    rows = [
        {"portfolio_id": ana.portfolio, "code": f"CDB{i:07}", "kind": "cdb"} for i in range(5001)
    ]
    refused(ana.client.table("fixed_income_papers").insert(rows), "PT409")


def test_export_and_account_deletion_include_fixed_income(database, people):
    ana, bruno = people
    for person in people:
        person.upload()
        person.upload(POSITION, "posicao-2026-12-29.xlsx")
    exported = ana.papers.export()
    assert {table: len(rows) for table, rows in exported.items()} == dict(zip(TABLES, (2, 3, 1)))
    assert ana.papers.count() == 2
    assert "CORRETORA" not in json.dumps(exported)

    ana.portfolios.delete_account()
    for table in TABLES:
        count = f"select count(*) from {table} where user_id = '{{}}'"
        assert database.sql(count.format(ana.sub)) == "0"
        assert database.sql(count.format(bruno.sub)) != "0"


def test_before_the_migration_only_this_route_answers_503(database, people):
    ana, _ = people
    database.sql(
        "alter table fixed_income_movements rename to hidden; notify pgrst, 'reload schema'"
    )
    try:
        import time

        for _ in range(40):
            if ana.api.get(ana.url).status_code == 503:
                break
            time.sleep(0.25)
        assert ana.api.get(ana.url).status_code == 503
        assert ana.api.get(f"{ana.base}/summary").status_code == 200
        preview = ana.upload(step="/preview").json()
        assert (preview["new"], preview["fixed_income"]) == (1, None)
        assert ana.upload().json()["imported"] == 1
    finally:
        database.sql(
            "alter table hidden rename to fixed_income_movements; notify pgrst, 'reload schema'"
        )
        time.sleep(1)
