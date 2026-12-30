"""Builds fictitious fund statements, with the layout of the PDF of Banco Inter."""

import random

HEADER = ("Histórico", "Data", "Qtd. cotas", "Valor Cotas", "Valor Bruto", "IOF", "IR")
_X = (45, 110, 155, 222, 306, 383, 442, 504)
OWNER = ("Agência: 0009 Conta: 12345678", "FULANA FICTICIA DA SILVA")
FUND = "FUNDO FICTICIO FIA"


def row(label, day, units, quota, gross, iof="R$ 0,00", tax="R$ 0,00", net=None) -> tuple:
    return (label, day, units, quota, gross, iof, tax, net or gross)


# Dois fundos inventados. Conferidos à mão: 100 x 2,00 = 200,00; 40 x 2,50 = 100,00;
# saldo de 140 x 3,00 = 420,00, com ganho de 100,00 e 20,00.
STOCK_ROWS = (
    row("APLICACAO", "02/03/2026", "100,00000000", "R$ 2,00000000", "R$ 200,00"),
    row("APLICACAO", "10/03/2026", "40,00000000", "R$ 2,50000000", "R$ 100,00"),
    row(
        *("Saldo Atual", "31/03/2026", "140,00000000", "R$ 3,00000000", "R$ 420,00"),
        *("R$ 0,00", "R$ 18,00", "R$ 402,00"),
    ),
)


def statement(
    *funds: tuple[str, tuple],
    total: tuple[str, str] | None = None,
    title: str = "EXTRATO DE MOVIMENTAÇÃO DE FUNDOS DE INVESTIMENTO",
    pages: int = 1,
) -> bytes:
    """PDF with one table per fund. ``pages`` splits the lines among pages."""
    y, texts = 640, [(145, 780, title), (290, 700, "Período de: 01/03/2026 a 31/03/2026")]
    texts += [(44, 720 - 10 * i, text) for i, text in enumerate(OWNER)]
    for name, rows in funds:
        texts.append((250, y, name))
        header = zip((49, 116, 160, 226, 307, 390, 451, 501), (*HEADER, "Valor Líquido"))
        texts += [(x, y - 14, text) for x, text in header]
        for number, cells in enumerate(rows):
            texts += [(x, y - 28 - 15 * number, text) for x, text in zip(_X, cells)]
        y -= 80 + 15 * len(rows)
    if total:
        texts += [(35, y, "TOTAL CONSOLIDADO EM 31/03/2026"), (305, y, total[0])]
        texts += [(503, y, total[1])]
    texts.append((51, 40, "Ouvidoria: 0800 000 0000"))
    # O PDF verdadeiro escreve os textos fora da ordem de leitura.
    random.Random(7).shuffle(texts)
    if pages == 1:
        return pdf([texts])
    cut = 590
    return pdf([[t for t in texts if t[1] >= cut], [t for t in texts if t[1] < cut]])


def pdf(pages: list[list[tuple]]) -> bytes:
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", None]
    objects.append(
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    )
    kids = []
    for texts in pages:
        stream = "\n".join(
            f"BT /F1 8 Tf 1 0 0 1 {x} {y} Tm ({text.replace('(', '').replace(')', '')}) Tj ET"
            for x, y, text in texts
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        content = len(objects)
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {content} 0 R "
            "/Resources << /Font << /F1 3 0 R >> >> >>"
        )
        kids.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    output, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += f"{number} 0 obj\n{body}\nendobj\n".encode("cp1252")
    start = len(output)
    output += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    output += b"".join(f"{offset:010} 00000 n \n".encode() for offset in offsets)
    output += f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\n".encode()
    return output + f"startxref\n{start}\n%%EOF\n".encode()
