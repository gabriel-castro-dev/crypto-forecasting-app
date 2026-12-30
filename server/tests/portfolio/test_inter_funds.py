"""Reading of the fund statement of Inter: layout, arithmetic and untrusted files."""

import io
import subprocess
from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pytest
from inter_files import FUND, STOCK_ROWS, pdf, row, statement
from pypdf import PdfReader, PdfWriter

from app.portfolio.b3_statement import StatementError
from app.portfolio.inter_funds import read_fund_statement

TODAY = date(2026, 4, 1)


def read(content):
    return read_fund_statement("extrato.pdf", content, TODAY)


def test_reads_movements_and_balance_placing_each_value_by_position():
    found = read(statement((FUND, STOCK_ROWS), total=("R$ 420,00", "R$ 402,00")))
    assert [(m.fund_name, m.kind, m.day, m.units, m.quota, m.gross) for m in found.movements] == [
        (FUND, "application", date(2026, 3, 2), Decimal(100), Decimal(2), Decimal(200)),
        (FUND, "application", date(2026, 3, 10), Decimal(40), Decimal("2.5"), Decimal(100)),
    ]
    (balance,) = found.balances
    assert (balance.units, balance.gross, balance.income_tax, balance.net) == (140, 420, 18, 402)
    assert (balance.day, balance.period_start) == (date(2026, 3, 31), date(2026, 3, 1))
    assert found.rejected == []


def test_reads_several_funds_redemption_and_half_yearly_tax():
    other = (
        row("RESGATE", "05/03/2026", "10,00000000", "R$ 12,00000000", "R$ 120,00", tax="R$ 4,50",
            net="R$ 115,50"),
        row("COME COTAS", "29/05/2025", "1,00000000", "R$ 11,00000000", "R$ 11,00", net="R$ 0,00"),
        row("Saldo Atual", "31/03/2026", "100,00000000", "R$ 1.000,50000000", "R$ 100.050,00"),
    )  # fmt: skip
    found = read(statement((FUND, STOCK_ROWS), ("OUTRO FICTICIO RF LP", other)))
    assert [m.kind for m in found.movements[2:]] == ["redemption", "come_cotas"]
    assert found.movements[2].income_tax == Decimal("4.5")
    assert {b.fund_name: b.gross for b in found.balances} == {
        FUND: 420,
        "OUTRO FICTICIO RF LP": 100_050,
    }


def test_table_continues_on_the_next_page():
    found = read(statement((FUND, STOCK_ROWS), pages=2))
    assert (len(found.movements), len(found.balances), found.rejected) == (2, 1, [])


@pytest.mark.parametrize(
    ("line", "reason"),
    [
        (row("APLICACAO", "02/03/2026", "100,00", "R$ 2,00", "R$ 250,00"), "valor bruto"),
        (row("APLICACAO", "02/03/2026", "1,00", "R$ 2,00", "R$ 2,00", net="R$ 1,00"), "líquido"),
        (row("APLICACAO", "31/02/2026", "1,00", "R$ 2,00", "R$ 2,00"), "data"),
        (row("APLICACAO", "02/03/2027", "1,00", "R$ 2,00", "R$ 2,00"), "data"),
        (row("APLICACAO", "02/03/2026", "x", "R$ 2,00", "R$ 2,00"), "número"),
        (row("CISAO", "02/03/2026", "1,00", "R$ 2,00", "R$ 2,00"), "ainda não sabemos"),
        (("APLICACAO", "02/03/2026", "1,00"), "colunas"),
    ],
)
def test_a_line_that_does_not_add_up_is_refused_with_the_reason(line, reason):
    found = read(statement((FUND, (line, *STOCK_ROWS))))
    assert len(found.movements) == 2
    (rejected,) = found.rejected
    assert reason in rejected.reason and rejected.row == 1


def test_total_that_does_not_match_the_funds_is_reported():
    found = read(statement((FUND, STOCK_ROWS), total=("R$ 999,00", "R$ 981,00")))
    assert "total" in found.rejected[0].reason


def test_files_that_are_not_the_statement():
    encrypted = PdfWriter(clone_from=PdfReader(io.BytesIO(statement((FUND, STOCK_ROWS)))))
    encrypted.encrypt("segredo")
    locked = io.BytesIO()
    encrypted.write(locked)
    for content, message in (
        (b"PK\x03\x04", "não é um PDF"),
        (b"%PDF-1.4 lixo", "Não conseguimos ler"),
        (b"%PDF-" + b"0" * (2 * 1024 * 1024), "2 MB"),
        (locked.getvalue(), "pede senha"),
        (pdf([[]] * 61), "páginas demais"),
        (pdf([[(10, 10, "Boleto")]]), "não é o extrato"),
        (statement((FUND, STOCK_ROWS), title="OUTRO BANCO"), "não é o extrato"),
    ):
        with pytest.raises(StatementError, match=message):
            read(content)


def test_a_file_that_takes_too_long_is_abandoned():
    with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("pdf", 1)):
        with pytest.raises(StatementError, match="Não conseguimos ler"):
            read(statement((FUND, STOCK_ROWS)))


def test_nothing_of_the_owner_is_kept():
    found = repr(read(statement((FUND, STOCK_ROWS))))
    for secret in ("FULANA", "12345678", "0009"):
        assert secret not in found
