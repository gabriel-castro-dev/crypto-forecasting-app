"""Builds fictitious B3 reports, with the layout described in app/portfolio/b3_format.py."""

import io

from openpyxl import Workbook

BROKER = "CORRETORA FICTICIA S/A"
MOVEMENTS_HEADER = [
    "Entrada/Saída",
    "Data",
    "Movimentação",
    "Produto",
    "Instituição",
    "Quantidade",
    "Preço unitário",
    "Valor da Operação",
]
SETTLEMENT = "Transferência - Liquidação"


def workbook(sheets: dict[str, list[list]]) -> bytes:
    book = Workbook()
    book.remove(book.active)
    for name, rows in sheets.items():
        sheet = book.create_sheet(name)
        for row in rows:
            sheet.append(row)
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def movements(*rows: tuple, header: list[str] | None = None) -> bytes:
    """``rows``: direction, date, movement, product, quantity, price, total."""
    lines = [[way, day, what, item, BROKER, *rest] for way, day, what, item, *rest in rows]
    return workbook({"Movimentação": [header or MOVEMENTS_HEADER, *lines]})


def trade(day: str, symbol: str, quantity, price, way: str = "Credito") -> tuple:
    return (
        way,
        day,
        SETTLEMENT,
        f"{symbol} - EMPRESA FICTICIA S.A.",
        quantity,
        price,
        quantity * price,
    )


def position(**quantities) -> bytes:
    header = [
        "Produto", "Instituição", "Conta", "Código de Negociação", "CNPJ da Empresa",
        "Código ISIN / Distribuição", "Tipo", "Escriturador", "Quantidade",
        "Quantidade Disponível", "Quantidade Indisponível", "Motivo",
        "Preço de Fechamento", "Valor Atualizado",
    ]  # fmt: skip
    rows = [
        [f"{symbol} - EMPRESA FICTICIA", BROKER, "987654", symbol, "00.000.000/0001-00",
         "BRFICTACNOR0", "ON", "BANCO", units, units, 0, "-", 10.0, units * 10.0]
        for symbol, units in quantities.items()
    ]  # fmt: skip
    total = [None] * 12 + ["Total", 1.0]
    treasury = [
        ["Produto", "Instituição", "Código ISIN", "Indexador", "Vencimento", "Quantidade"],
        ["Tesouro Selic 2029", BROKER, "BRSTNCLF0000", "SELIC", "01/03/2029", 0.5],
    ]
    return workbook({"Acoes": [header, *rows, total], "Tesouro Direto": treasury})
