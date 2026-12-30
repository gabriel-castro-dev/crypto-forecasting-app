"""Spreadsheet and fund statement in one import: exchange, fixed income and funds together."""

from datetime import date
from itertools import permutations
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from b3_files import movements, papers_position, trade, workbook
from inter_files import FUND, STOCK_ROWS, statement
from postgrest.exceptions import APIError
from test_portfolio_journey import api  # noqa: F401 - fixture

from app.market_data.calendar import settlement_date
from app.portfolio.b3_statement import read_statement
from app.portfolio.fixed_income_import import plan_fixed_income
from app.portfolio.fund_import import plan_fund_import
from app.portfolio.importing import plan_import
from app.portfolio.inter_funds import read_fund_statement
from app.repositories.fixed_income_repository import FixedIncomeRepository
from app.repositories.funds_repository import FundsRepository
from app.repositories.portfolio_repository import PortfolioRepository

PDF = statement((FUND, STOCK_ROWS))
SYMBOL = "TUDO3"


def register(database) -> int:
    database.sql(
        "insert into assets (market, symbol, name, asset_class) "
        f"values ('b3', '{SYMBOL}', 'Tudo', 'stock') on conflict do nothing"
    )
    return int(database.sql(f"select id from assets where symbol = '{SYMBOL}'"))


def sheet(day: date) -> bytes:
    text = f"{day:%d/%m/%Y}"
    return movements(
        trade(text, SYMBOL, 10, 20.0),
        ("Credito", text, "APLICAÇÃO", "CDB - CDB0000TUDO", 50000, 0.01, 500),
    )


def test_the_three_books_in_one_import(database, api):  # noqa: F811
    client, sessions = api
    asset, day = register(database), settlement_date(sessions[-10])
    database.sql(
        f"insert into daily_bars values ({asset}, '{sessions[-1]}', 25, 25, 25, 25, 25, 1, 't')"
    )
    base = f"/api/v1/portfolios/{client.post('/api/v1/portfolios', json={}).json()['id']}"
    excel = ("files", ("movimentacao.xlsx", sheet(day)))
    files = [excel, ("files", ("extrato.pdf", PDF))]

    preview = client.post(f"{base}/imports/preview", files=files).json()
    assert (preview["new"], preview["fixed_income"]["new"], preview["funds"][0]["new"]) == (1, 1, 2)
    assert client.get(f"{base}/imports").json() == []

    done = client.post(f"{base}/imports", files=files)
    assert done.status_code == 201, done.text
    counts = ("imported", "fixed_income_imported", "fund_movements")
    assert [done.json()[name] for name in counts] == [1, 1, 2]
    (batch,) = client.get(f"{base}/imports").json()
    assert (set(batch["reports"]), batch["accepted"]) == ({"movements", "funds"}, 4)
    again = client.post(f"{base}/imports", files=files).json()
    assert [again[name] for name in counts] == [0, 0, 0] and again["batch_id"] is None

    wealth = client.get(f"{base}/wealth").json()
    assert wealth["unavailable_classes"] == []
    values = {row["asset_class"]: row["value"] for row in wealth["classes"]}
    assert values.keys() == {"stock", "fixed_income", "fund"}
    assert (values["stock"], values["fund"]) == (250, 420)
    assert wealth["total"] == pytest.approx(sum(values.values()), abs=0.01)
    from app.controllers.deps import get_firebase_identity, get_preferences_repo

    for firebase in (get_firebase_identity, get_preferences_repo):
        client.app.dependency_overrides[firebase] = lambda: MagicMock()
    account = client.get("/api/v1/account").json()
    assert account["fixed_income_count"] == 1 and account["fund_movements_count"] == 2

    assert client.delete(f"{base}/imports/{batch['id']}").status_code == 204
    wealth = client.get(f"{base}/wealth").json()
    assert (wealth["total"], wealth["classes"], wealth["started_on"]) == (0, [], None)


def test_the_order_of_the_three_files_does_not_matter(database, api):  # noqa: F811
    client, sessions = api
    asset, bought, last = register(database), sessions[-30], sessions[-1]
    database.sql(
        f"insert into daily_bars values ({asset}, '{last}', 25, 25, 25, 25, 25, 1, 't') "
        "on conflict do nothing;"
        # Outro teste grava CDI também em feriado da B3, no mesmo banco.
        "delete from benchmark_values where code = 'CDI';"
        "insert into benchmark_values select 'CDI', d, 0.05, 't' from (values "
        + ",".join(f"('{day}'::date)" for day in sessions[-40:])
        + ") v (d) on conflict (code, date) do update set value = 0.05"
    )
    # 80% do CDI em 29 dias úteis: 500 × 1,0004^29 = 505,83.
    papers = papers_position(
        (
            *("CDB - BANCO X", "BANCO X S/A", "CDB0000TUDO", "DI"),
            *(f"{bought:%d/%m/%Y}", "01/12/2029", 50000, 505.83),
        )
    )
    files = [
        ("files", ("movimentacao.xlsx", sheet(bought))),
        ("files", (f"posicao-{last}.xlsx", workbook({"Renda Fixa": papers}))),
        ("files", ("extrato.pdf", PDF)),
    ]

    def wealth_after(*imports) -> dict:
        name = {"name": f"Carteira {uuid4()}"}
        base = f"/api/v1/portfolios/{client.post('/api/v1/portfolios', json=name).json()['id']}"
        for batch in imports:
            assert client.post(f"{base}/imports", files=batch).status_code == 201
        (paper,) = client.get(f"{base}/fixed-income").json()["papers"]
        assert (paper["rate_source"], paper["invested"]) == ("report", 500)
        assert paper["inferred_rate"] == pytest.approx(80, abs=0.2)
        assert paper["reported_quantity"] is None
        wealth = client.get(f"{base}/wealth").json()
        return {k: v for k, v in wealth.items() if k not in ("portfolio_id", "name")}

    together = wealth_after(files)
    for order in permutations(files):
        assert wealth_after(*([file] for file in order)) == together


def test_a_failure_in_the_funds_undoes_the_spreadsheet_too(database):
    asset = register(database)
    _, client = database.new_person()
    repo = PortfolioRepository(supabase=client)
    portfolio = repo.get_or_create("Minha carteira", "real")["id"]
    today = date(2026, 12, 30)
    statements = [read_statement("m.xlsx", sheet(date(2026, 12, 15)), today)]
    plan = plan_import(statements, [], {SYMBOL: asset})
    plan.fixed_income = plan_fixed_income(statements, [])
    # CNPJ fora do cadastro: o banco recusa o fundo, depois de aceitar a planilha.
    funds = plan_fund_import(
        [read_fund_statement("x.pdf", PDF, today)], [], [], {FUND: "99999999999999"}
    )
    with pytest.raises(APIError) as error:
        repo.save_import(portfolio, plan, 0, funds)
    assert error.value.code == "23503"
    assert repo.imports(portfolio) == repo.transactions(portfolio) == []
    assert FixedIncomeRepository(supabase=client).papers(portfolio) == []
    assert FundsRepository(supabase=client).movements(portfolio) == []

    _, stranger = database.new_person()
    with pytest.raises(APIError):
        PortfolioRepository(supabase=stranger).save_import(portfolio, plan, 0, funds)
    assert repo.imports(portfolio) == []
