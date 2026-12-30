"""Reading of fixed income in the B3 reports and what an import adds. Fictitious data."""

from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import pytest
from b3_files import SETTLEMENT, movements, papers_position, treasury_position, workbook

from app.portfolio import b3_format
from app.portfolio.b3_statement import read_statement
from app.portfolio.fixed_income import Indexer, PaperKind, held_quantity
from app.portfolio.fixed_income_import import plan_fixed_income

TODAY = date(2026, 12, 30)
CDB = "CDB - CDB0000TEST"
REDEEMED = f"{CDB} - BANCO FICTICIO S/A"


def read(content, name="movimentacao-2026-12-30-10-00-00.xlsx"):
    return read_statement(name, content, TODAY)


def test_movements_of_papers():
    statement = read(
        movements(
            ("Credito", "01/12/2026", "APLICAÇÃO", CDB, 50000, 0.01, 500),
            ("Debito", "10/12/2026", "RESGATE ANTECIPADO/", REDEEMED, 20000, 0.0100406, 200.81),
            ("Debito", "11/12/2026", "RESGATE ANTECIPADO", REDEEMED, 10000, 0.0100447, 100.45),
            ("Debito", "12/12/2026", "VENCIMENTO", REDEEMED, 20000, 0.01005, 201),
            ("Credito", "02/12/2026", "COMPRA / VENDA", "LIG - LIG000TEST", 100, 1.05, 105),
            ("Debito", "03/12/2026", "COMPRA / VENDA", "LIG - LIG000TEST - X", 100, 1.06, 106),
            ("Credito", "02/12/2026", "Compra", "Tesouro IPCA+ 2035", 0.25, 2400, 600),
            ("Credito", "02/12/2026", "Pagamento de Juros", "CRA - CRA000TEST", "-", "-", 12.5),
            ("Credito", "02/12/2026", SETTLEMENT, "DEB - DEBT11 - EMPRESA", 1, 1000, 1000),
        )
    )
    assert statement.rejected == [] and statement.left_out == {}
    assert [(m.code, m.kind.value, m.quantity, m.amount) for m in statement.paper_movements] == [
        ("CDB0000TEST", "application", 50000, 500),
        ("CDB0000TEST", "redemption", 20000, D("200.81")),
        ("CDB0000TEST", "redemption", 10000, D("100.45")),
        ("CDB0000TEST", "redemption", 20000, 201),
        ("LIG000TEST", "application", 100, 105),
        ("LIG000TEST", "sale", 100, 106),
        ("TESOURO IPCA+ 2035", "application", D("0.25"), 600),
        ("CRA000TEST", "interest", 0, D("12.5")),
        ("DEBT11", "application", 1, 1000),
    ]
    papers = statement.papers
    # O emissor só aparece no resgate; a corretora nunca é o emissor.
    assert papers["CDB0000TEST"].issuer == "Banco Ficticio"
    assert papers["CRA000TEST"].issuer is None
    treasury = papers["TESOURO IPCA+ 2035"]
    assert (treasury.kind, treasury.indexer) == (PaperKind.TREASURY, Indexer.IPCA)
    assert treasury.name == "Tesouro IPCA+ 2035"


def test_bank_of_the_application_is_the_issuer_until_a_redemption_tells_it():
    header = ["Entrada/Saída", "Data", "Movimentação", "Produto", "Instituição", "Quantidade",
              "Preço unitário", "Valor da Operação"]  # fmt: skip
    row = ["Credito", "01/12/2026", "APLICAÇÃO", CDB, "BANCO FICTICIO S/A", 1, 1, 1]
    statement = read(workbook({"Movimentação": [header, row]}))
    assert statement.papers["CDB0000TEST"].issuer == "Banco Ficticio"


def test_nothing_of_fixed_income_disappears_in_silence():
    statement = read(
        movements(
            ("Credito", "01/12/2026", "Transferência", CDB, 100, "-", "-"),
            ("Credito", "01/12/2026", "Amortização", CDB, 100, 1, 100),
            ("Credito", "01/12/2026", "APLICAÇÃO", "CDB - BANCO SEM CODIGO", 100, 1, 100),
            ("Credito", "01/12/2026", "APLICAÇÃO", CDB, "-", 1, 100),
            ("Credito", "01/12/2026", "APLICAÇÃO", CDB, 100, "-", "-"),
        )
    )
    assert statement.paper_movements == []
    assert {k: v.rows for k, v in statement.left_out.items()} == {b3_format.CUSTODY: [2]}
    assert [(row.row, row.reason) for row in statement.rejected] == [
        (3, 'CDB0000TEST: "Amortização" ainda não é calculado pelo app'),
        (4, "renda fixa sem código do papel"),
        (5, "CDB0000TEST: quantidade inválida"),
        (6, "CDB0000TEST: movimento sem valor"),
    ]


def position_file(day="2026-12-29", units=8000, value=8400.0):
    return read(
        workbook(
            {
                "Renda Fixa": papers_position(
                    ("CDB - BANCO FICTICIO S/A", "BANCO FICTICIO S/A", "CDB0000TEST", "DI",
                     "01/12/2026", "01/12/2028", units, value),
                ),
                "Tesouro Direto": treasury_position(
                    ("Tesouro Selic 2029", "SELIC", "01/03/2029", 0.5, 7000.0, 7120.0),
                ),
            }
        ),
        f"posicao-{day}-09-00-00.xlsx",
    )  # fmt: skip


def test_position_of_papers():
    statement = position_file()
    assert statement.rejected == [] and statement.report == "position"
    cdb = statement.papers["CDB0000TEST"]
    assert (cdb.issuer, cdb.indexer, cdb.rate) == ("Banco Ficticio", Indexer.CDI, None)
    assert (cdb.issued_on, cdb.maturity_date) == (date(2026, 12, 1), date(2028, 12, 1))
    held = statement.paper_holdings
    assert (held["CDB0000TEST"].quantity, held["CDB0000TEST"].value) == (8000, 8400)
    selic = held["TESOURO SELIC 2029"]
    assert (selic.quantity, selic.applied, selic.value) == (D("0.5"), 7000, 7120)


def test_same_file_again_adds_nothing():
    twice = [("Credito", "01/12/2026", "APLICAÇÃO", CDB, 100, 1, 100)] * 2
    statement = read(movements(*twice))
    first = plan_fixed_income([statement, statement], [])
    assert (len(first.new), first.existing, list(first.papers)) == (2, 0, ["CDB0000TEST"])
    again = plan_fixed_income([statement], first.new)
    assert (again.new, again.existing, again.papers, again.is_empty) == ([], 2, {}, True)


def test_a_movement_typed_before_the_file_is_not_repeated():
    statement = read(movements(("Credito", "01/12/2026", "APLICAÇÃO", CDB, 10000, 0.01, 100)))
    row = statement.paper_movements[0]
    typed = replace(row, id="m1", quantity=D(100), fingerprint=None, source="manual")
    plan = plan_fixed_income([statement], [typed])
    assert (plan.new, plan.existing) == ([], 1)
    assert plan.matches == [("m1", row.fingerprint)]


@pytest.mark.parametrize("has_history", [True, False])
def test_position_opens_only_papers_without_history(has_history):
    history = read(movements(("Credito", "01/12/2026", "APLICAÇÃO", CDB, 8000, 1, 8000)))
    files = [position_file(), history] if has_history else [position_file()]
    plan = plan_fixed_income(files, [])
    opened = {m.code: (m.kind.value, m.amount) for m in plan.new}
    assert opened == {
        "CDB0000TEST": ("application", 8000) if has_history else ("opening", None),
        "TESOURO SELIC 2029": ("opening", 7000),
    }
    assert {r.code: r.value for r in plan.reports} == {
        "CDB0000TEST": 8400,
        "TESOURO SELIC 2029": 7120,
    }
    assert plan.papers["CDB0000TEST"].maturity_date == date(2028, 12, 1)


def test_a_redemption_without_its_application_does_not_hide_the_paper():
    # Movimentação de um mês só: traz o resgate de parte do CDB, e não a aplicação.
    short = read(
        movements(("Debito", "10/12/2026", "RESGATE ANTECIPADO/", REDEEMED, 2000, 1, 2000))
    )
    first = plan_fixed_income([short, position_file()], [])
    opened = {m.code: m.kind.value for m in first.new if m.kind.value == "opening"}
    assert opened == {"CDB0000TEST": "opening", "TESOURO SELIC 2029": "opening"}
    assert held_quantity([m for m in first.new if m.code == "CDB0000TEST"]) == 8000

    # Depois chega a planilha completa: a história explica tudo e nada entra em dobro.
    whole = read(
        movements(
            ("Credito", "01/12/2026", "APLICAÇÃO", CDB, 10000, 1, 10000),
            ("Debito", "10/12/2026", "RESGATE ANTECIPADO/", REDEEMED, 2000, 1, 2000),
        )
    )
    second = plan_fixed_income([whole, position_file()], first.new)
    assert [(m.code, m.kind.value) for m in second.new] == [("CDB0000TEST", "application")]
    assert second.existing == 1
    assert held_quantity([m for m in [*first.new, *second.new] if m.code == "CDB0000TEST"]) == 8000


@pytest.mark.parametrize(
    ("cell", "name"),
    [
        ("BANCO DO LITORAL S.A.", "Banco do Litoral"),
        ("BANCO XYZ SERRANO S/A", "Banco XYZ Serrano"),
        ("Banco Vale Verde", "Banco Vale Verde"),
        ("", None),
    ],
)
def test_the_bank_is_shown_as_people_write_it(cell, name):
    assert b3_format.issuer_of(cell) == name
