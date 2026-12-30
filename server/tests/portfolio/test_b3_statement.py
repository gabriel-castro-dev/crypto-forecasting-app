"""Reading of B3 reports. The files are built by code, with fictitious data."""

import io
import zipfile
from datetime import date
from decimal import Decimal as D

import pytest
from b3_files import SETTLEMENT, movements, position, trade, workbook

from app.portfolio import b3_format, b3_statement
from app.portfolio.b3_statement import StatementError, read_statement

TODAY = date(2026, 12, 30)


def read(content, name="movimentacao-2026-12-30-10-00-00.xlsx"):
    return read_statement(name, content, TODAY)


def summary(statement):
    return [
        (t.kind.value, t.source_symbol, t.trade_date, t.quantity, t.price, t.amount)
        for t in statement.transactions
    ]


def test_trades_use_the_session_of_the_trade_not_of_the_settlement():
    statement = read(movements(trade("30/12/2026", "WEGE3", 20, 45.8)))
    assert summary(statement) == [
        ("buy", "WEGE3", date(2026, 12, 28), D(20), D("45.8"), None),
    ]
    assert (statement.first_day, statement.last_day) == (date(2026, 12, 30), date(2026, 12, 30))


def test_every_kind_of_movement():
    item = "ITUB4 - ITAU"
    statement = read(
        movements(
            trade("30/12/2026", "PETR4F", 7, 30.0, way="Debito"),
            ("Credito", "04/12/2026", "Dividendo", item, 200, 0.84, 168.0),
            ("Credito", "04/12/2026", "Juros Sobre Capital Próprio", item, 200, 0.2, 33.0),
            ("Credito", "04/12/2026", "Rendimento", "KNCR11 - KINEA", 50, 1.05, 52.5),
            ("Credito", "04/12/2026", "Reembolso", item, 10, "-", 8.4),
            ("Credito", "04/12/2026", "Bonificação em Ativos", item, 2.5, "-", "-"),
            ("Credito", "04/12/2026", "Desdobro", item, 100, "-", "-"),
            ("Credito", "04/12/2026", "Grupamento", item, 10, "-", "-"),
            ("Credito", "04/12/2026", "Leilão de Fração", item, 0.5, 40.0, 20.0),
        )
    )
    day = date(2026, 12, 4)
    assert summary(statement) == [
        ("sell", "PETR4", date(2026, 12, 28), D(7), D(30), None),
        ("dividend", "ITUB4", day, D(200), D("0.84"), D(168)),
        # O valor da B3 já vem líquido: 200 × 0,20 = 40, menos 17,5%.
        ("jcp", "ITUB4", day, D(200), D("0.2"), D(33)),
        ("income", "KNCR11", day, D(50), D("1.05"), D("52.5")),
        ("reimbursement", "ITUB4", day, D(10), None, D("8.4")),
        ("bonus", "ITUB4", day, D("2.5"), None, None),
        ("split", "ITUB4", day, D(100), None, None),
        ("reverse_split", "ITUB4", day, D(10), None, None),
        ("sell", "ITUB4", day, D("0.5"), D(40), None),
    ]


def test_rows_outside_the_portfolio_are_ignored_and_unknown_events_are_reported():
    statement = read(
        movements(
            ("Credito", "05/12/2026", "Transferência", "PETR4 - PETROBRAS", 50, "-", "-"),
            ("Credito", "05/12/2026", SETTLEMENT, "PETR4 - PETROBRAS", 50, "-", "-"),
            ("Credito", "05/12/2026", "Dividendo - Transferido", "PETR4 - PETROBRAS", 50, 1, 50),
            ("Debito", "05/12/2026", "COMPRA / VENDA", "Tesouro Selic 2029", 1, 15000, 15000),
            ("Debito", "05/12/2026", SETTLEMENT, "Opção de Compra - PETRK300", 100, 1, 100),
            ("Credito", "05/12/2026", "Compra", "Futuro - WDOV25", 0, "-", "-"),
            ("Credito", "05/12/2026", "Direito de Subscrição", "HGLG12 - CSHG", 3, "-", "-"),
            ("Credito", "05/12/2026", "Incorporação", "PETR4 - PETROBRAS", 5, "-", "-"),
            ("Debito", "05/12/2026", "Dividendo", "PETR4 - PETROBRAS", 5, 1, 5),
            ("Credito", "31/02/2026", "Dividendo", "PETR4 - PETROBRAS", 5, 1, 5),
            ("Credito", "05/12/2026", "Dividendo", "PETR4 - PETROBRAS", "=1+1", 1, 5),
        )
    )
    assert statement.transactions == []
    assert [(m.code, m.kind.value) for m in statement.paper_movements] == [
        ("TESOURO SELIC 2029", "sale")
    ]
    assert {reason: entry.rows for reason, entry in statement.left_out.items()} == {
        b3_format.CUSTODY: [2, 4],
        b3_format.LENDING: [3],
        b3_format.NOT_FOLLOWED: [6, 7, 8],
    }
    assert statement.ignored == 6
    assert [(row.row, row.reason) for row in statement.rejected] == [
        (9, 'PETR4: "Incorporação" ainda não é calculado pelo app'),
        (10, 'PETR4: "Dividendo" ainda não é calculado pelo app'),
        (11, "data inválida"),
        (12, "PETR4: quantidade inválida"),
    ]


def test_header_tolerates_case_accents_spaces_extra_columns_and_order():
    header = ["  ENTRADA/SAIDA ", "Conta", "data", "Movimentacao", "PRODUTO", "Quantidade ",
              "Preço  Unitário", "VALOR DA OPERAÇÃO"]  # fmt: skip
    row = [
        "Crédito",
        "123456",
        "04/12/2026",
        "DIVIDENDO",
        "itub4 - Itaú",
        "1.000,00",
        "0,84",
        "R$ 840,00",
    ]
    content = workbook({"Plan1": [["Extrato"], [], header, row]})
    assert summary(read(content)) == [
        ("dividend", "ITUB4", date(2026, 12, 4), D(1000), D("0.84"), D(840))
    ]


def test_equal_trades_have_distinct_and_repeatable_fingerprints():
    twice = [trade("30/12/2026", "TAEE4", 10, 12.5)] * 2
    first = [t.fingerprint for t in read(movements(*twice)).transactions]
    assert len(set(first)) == 2
    # A mesma linha em outro arquivo, com outro nome de corretora e mais lançamentos.
    other = read(movements(trade("29/12/2026", "WEGE3", 1, 40), *twice)).transactions
    assert [t.fingerprint for t in other][1:] == first


def test_position_sums_brokers_and_takes_the_date_from_the_name():
    statement = read(position(ITUB4=200, HGLG11=35), "posicao-2026-12-29-09-00-00.xlsx")
    assert statement.report == "position"
    assert statement.holdings == {"ITUB4": D(200), "HGLG11": D(35)}
    assert statement.holdings_date == date(2026, 12, 29)
    assert read(position(ITUB4=1), "minha.xlsx").holdings_date == TODAY


def test_nothing_personal_survives_the_reading():
    statement = read(position(ITUB4=200))
    assert "987654" not in repr(statement) and "FICTICIA" not in repr(statement)


def test_reads_files_that_declare_a_single_used_cell():
    content = movements(trade("30/12/2026", "WEGE3", 20, 45.8))
    rewritten = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(content)) as source, zipfile.ZipFile(rewritten, "w") as target:
        for name in source.namelist():
            data = source.read(name)
            target.writestr(name, data.replace(b'<dimension ref="A1:H2"', b'<dimension ref="A1"'))
    assert len(read(rewritten.getvalue()).transactions) == 1


def _zip(**entries):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as package:
        for name, data in entries.items():
            package.writestr(name, data)
    return output.getvalue()


@pytest.mark.parametrize(
    ("name", "content", "message"),
    [
        ("extrato.pdf", b"%PDF-1.7", "não é Excel"),
        ("extrato.xlsx", b"%PDF-1.7", "não é Excel"),
        ("extrato.xlsx", _zip(a="b"), "não é Excel"),
        ("extrato.xlsx", b"PK" + b"0" * (5 * 1024 * 1024), "passa de 5 MB"),
        ("extrato.xlsx", _zip(bomba=b"0" * (21 * 1024 * 1024)), "grande demais por dentro"),
        ("extrato.xlsx", _zip(sharedStrings=b"0" * (6 * 1024 * 1024)), "grande demais por dentro"),
        ("extrato.xlsx", workbook({"A": [["nome", "valor"], ["x", 1]]}), "Não reconhecemos"),
        (
            "extrato.xlsx",
            workbook({"N": [["Data do Negócio", "Tipo de Movimentação", "Código de Negociação",
                             "Quantidade", "Preço de Fechamento"]]}),
            "relatório de Negociação",
        ),
    ],
    ids=["pdf", "pdf-renomeado", "zip", "5mb", "bomba", "textos", "colunas", "negociacao"],
)  # fmt: skip
def test_files_that_cannot_be_used(name, content, message):
    with pytest.raises(StatementError, match=message):
        read(content, name)


def test_too_many_rows(monkeypatch):
    monkeypatch.setattr(b3_statement, "MAX_ROWS", 3)
    with pytest.raises(StatementError, match="passa de 3 linhas"):
        read(movements(*[trade("30/12/2026", "WEGE3", 1, 40)] * 5))


def test_xml_entities_are_refused():
    """Entidades aninhadas ("billion laughs") dentro da planilha: o defusedxml recusa antes de expandir."""
    bomb = (
        '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaaaaaaaa">'
        '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>&b;</t></is></c></row>'
        "</sheetData></worksheet>"
    )
    content = movements(trade("30/12/2026", "WEGE3", 20, 45.8))
    rewritten = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(content)) as source, zipfile.ZipFile(rewritten, "w") as target:
        for name in source.namelist():
            target.writestr(name, bomb if "sheet1" in name else source.read(name))
    with pytest.raises(StatementError, match="não é Excel"):
        read(rewritten.getvalue())
