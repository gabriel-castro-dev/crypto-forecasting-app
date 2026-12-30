"""Reads the PDF statement of investment funds of Banco Inter, without keeping the file."""

import json
import os
import re
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app.portfolio.b3_format import normalize
from app.portfolio.b3_statement import RejectedRow, StatementError
from app.portfolio.funds import FundBalance, FundMovement, FundMovementKind

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_ROWS = 5_000
_TIMEOUT_SECONDS = 20
_WORKER = Path(__file__).with_name("pdf_worker.py")

_TITLE = "extrato de movimentacao de fundos de investimento"
_COLUMNS = {
    "historico": "label",
    "data": "day",
    "qtd. cotas": "units",
    "valor cotas": "quota",
    "valor bruto": "gross",
    "iof": "iof",
    "ir": "income_tax",
    "valor liquido": "net",
}
_AMOUNTS = ("units", "quota", "gross", "iof", "income_tax", "net")
_KINDS = {
    "aplicacao": FundMovementKind.APPLICATION,
    "resgate": FundMovementKind.REDEMPTION,
    "come cotas": FundMovementKind.COME_COTAS,
}
_BALANCE = "saldo atual"
_OPENING = "saldo anterior"
_TOTAL = "total consolidado"
# Um texto da mesma linha pode variar uma fração de ponto na altura.
_LINE_HEIGHT = 3
# O nome do fundo fica logo acima do cabeçalho da tabela, em uma ou mais linhas.
_NAME_GAP = 18
_MAX_NAME = 160
_OLDEST = date(1990, 1, 1)
_LARGEST = Decimal("1e11")
_CENT = Decimal("0.01")

_DATE = re.compile(r"\d{2}/\d{2}/\d{4}")
_PERIOD = re.compile(r"periodo de:\s*(\d{2}/\d{2}/\d{4})")
_NUMBER = re.compile(r"-?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?")


@dataclass(slots=True)
class FundStatement:
    """Content of one statement.

    Attributes:
        rejected: Lines that need the person's attention, by position in the tables.
    """

    movements: list[FundMovement] = field(default_factory=list)
    balances: list[FundBalance] = field(default_factory=list)
    rejected: list[RejectedRow] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class _Line:
    y: float
    cells: list[tuple[float, str]]

    @property
    def text(self) -> str:
        return " ".join(text for _, text in self.cells)


def read_fund_statement(file_name: str, content: bytes, today: date) -> FundStatement:
    """Read one ``.pdf`` statement.

    Raises:
        StatementError: When the file is too large, asks for a password or is not the
            statement of funds of Inter.
    """
    if len(content) > MAX_FILE_BYTES:
        raise StatementError(f'"{file_name}" passa de 2 MB. Baixe um período menor.')
    if not content.startswith(b"%PDF-"):
        raise StatementError(f'"{file_name}" não é um PDF. Baixe o extrato no Inter de novo.')
    return parse_pages(file_name, _extract(file_name, content), today)


def _extract(file_name: str, content: bytes) -> list[list[list]]:
    """Positioned text of each page, read by a process that can be stopped."""
    try:
        done = subprocess.run(
            # -I: ignora variáveis de ambiente e não importa nada da pasta atual.
            [sys.executable, "-I", str(_WORKER)],
            input=content,
            capture_output=True,
            timeout=_TIMEOUT_SECONDS,
            env=_worker_env(),
        )
        result = json.loads(done.stdout)
    except (subprocess.TimeoutExpired, ValueError):
        result = {"error": "unreadable"}
    problem = result.get("error")
    if problem == "password":
        raise StatementError(
            f'"{file_name}" pede senha. Abra o PDF, salve uma cópia sem senha e envie a cópia.'
        )
    if problem == "pages":
        raise StatementError(f'"{file_name}" tem páginas demais. Baixe um período menor.')
    if problem:
        raise StatementError(f'Não conseguimos ler "{file_name}". Baixe o arquivo de novo.')
    return result["pages"]


def _worker_env() -> dict[str, str]:
    """No secret of the server reaches the process that opens the file."""
    return {name: os.environ[name] for name in ("SYSTEMROOT",) if name in os.environ}


def parse_pages(file_name: str, pages: list[list[list]], today: date) -> FundStatement:
    """Turn positioned text into movements and balances.

    The text of the PDF comes out of order, so each value is placed by its position on the
    page and confirmed by the arithmetic of the line.
    """
    reader = _Reader(today)
    is_statement = False
    for page in pages:
        lines = _lines(page)
        is_statement |= any(_TITLE in normalize(line.text) for line in lines)
        reader.read_page(lines)
    if not is_statement or not reader.has_table:
        raise StatementError(
            f'"{file_name}" não é o extrato de fundos do Inter. '
            "Baixe o extrato de movimentação de fundos de investimento, em PDF."
        )
    return reader.finish()


class _Reader:
    def __init__(self, today: date):
        self._latest = today + timedelta(days=5)
        self._statement = FundStatement()
        self._columns: dict[str, float] | None = None
        self._fund: str | None = None
        self._period_start: date | None = None
        self._total: tuple[Decimal, Decimal] | None = None
        self._rows = 0

    @property
    def has_table(self) -> bool:
        return self._columns is not None

    def read_page(self, lines: list[_Line]) -> None:
        for position, line in enumerate(lines):
            period = _PERIOD.search(normalize(line.text))
            if period and self._period_start is None:
                self._period_start = _to_date(period[1])
            header = {_COLUMNS.get(normalize(text)): x for x, text in line.cells}
            if header.keys() >= set(_COLUMNS.values()):
                self._columns = {name: x for name, x in header.items() if name}
                self._fund = _name_above(lines, position) or self._fund
            elif self._columns:
                self._read_line(line)

    def finish(self) -> FundStatement:
        balances = self._statement.balances
        if self._total and not self._statement.rejected:
            informed = (sum(b.gross for b in balances), sum(b.net for b in balances))
            if any(abs(a - b) > _CENT for a, b in zip(informed, self._total)):
                self._reject("o total do extrato não bate com a soma dos fundos")
        return self._statement

    def _read_line(self, line: _Line) -> None:
        cells: dict[str, list[str]] = {}
        for x, text in line.cells:
            name = min(self._columns, key=lambda column: abs(self._columns[column] - x))
            cells.setdefault(name, []).append(text)
        label = normalize(" ".join(cells.get("label", [])))
        if normalize(line.text).startswith(_TOTAL):
            amounts = [_to_decimal(" ".join(cells.get(name, []))) for name in ("gross", "net")]
            if None not in amounts:
                self._total = tuple(amounts)
            return
        if not _DATE.fullmatch(" ".join(cells.get("day", []))):
            return  # rodapé, telefone, número da página
        self._rows += 1
        if self._rows > MAX_ROWS:
            raise StatementError("O extrato tem linhas demais. Baixe um período menor.")
        if label.startswith(_OPENING):
            return
        if any(len(cells.get(name, [])) != 1 for name in _COLUMNS.values()):
            return self._reject("valores fora das colunas esperadas")
        self._read_row(label, {name: texts[0] for name, texts in cells.items()})

    def _read_row(self, label: str, cells: dict[str, str]) -> None:
        day = _to_date(cells["day"])
        if day is None or not _OLDEST <= day <= self._latest:
            return self._reject("data inválida")
        amounts = {name: _to_decimal(cells[name]) for name in _AMOUNTS}
        if any(value is None or abs(value) > _LARGEST for value in amounts.values()):
            return self._reject("valor que não é número")
        # Saída pode vir com sinal; o tipo da linha já diz a direção.
        amounts = {name: abs(value) for name, value in amounts.items()}
        if not self._fund:
            return self._reject("não encontramos o nome do fundo")
        kind = next(
            (kind for text, kind in _KINDS.items() if label.replace("-", " ").startswith(text)),
            None,
        )
        is_balance = label.startswith(_BALANCE)
        if not kind and not is_balance:
            return self._reject("movimento que ainda não sabemos ler")
        problem = _check(amounts, kind)
        if problem:
            return self._reject(problem)
        if is_balance:
            self._statement.balances.append(
                FundBalance(
                    fund_name=self._fund, day=day, period_start=self._period_start, **amounts
                )
            )
        elif not amounts["units"]:
            self._reject("movimento sem cotas")
        else:
            del amounts["net"]
            self._statement.movements.append(
                FundMovement(fund_name=self._fund, kind=kind, day=day, **amounts)
            )

    def _reject(self, reason: str) -> None:
        self._statement.rejected.append(RejectedRow(self._rows, reason))


def _check(amounts: dict[str, Decimal], kind: FundMovementKind | None) -> str | None:
    """Why the values of a line contradict each other, or ``None``."""
    # As cotas têm 8 casas: em posição grande, o arredondamento passa de um centavo.
    tolerance = 2 * _CENT + (amounts["units"] + amounts["quota"]) * Decimal("1e-8")
    if amounts["units"] and not amounts["quota"]:
        return "cota sem valor"
    if abs(amounts["units"] * amounts["quota"] - amounts["gross"]) > tolerance:
        return "a conta cotas x valor da cota não dá o valor bruto"
    taxes = amounts["iof"] + amounts["income_tax"]
    # Na linha do come-cotas o próprio bruto é o imposto.
    if kind is not FundMovementKind.COME_COTAS and (
        abs(amounts["gross"] - taxes - amounts["net"]) > _CENT
    ):
        return "a conta bruto menos impostos não dá o valor líquido"
    return None


def _lines(fragments: list[list]) -> list[_Line]:
    """Group the text of a page into lines, from top to bottom."""
    lines: list[_Line] = []
    for x, y, text in sorted(fragments, key=lambda fragment: -fragment[1]):
        if not lines or lines[-1].y - y > _LINE_HEIGHT:
            lines.append(_Line(y, []))
        lines[-1].cells.append((x, text))
    for line in lines:
        line.cells.sort()
    return lines


def _name_above(lines: list[_Line], header: int) -> str | None:
    """Name of the fund: the text right above the header of its table."""
    return " ".join(reversed(list(_name_lines(lines, header))))[:_MAX_NAME].strip() or None


def _name_lines(lines: list[_Line], header: int) -> Iterator[str]:
    below = lines[header].y
    for line in reversed(lines[:header]):
        text = normalize(line.text)
        if below - line.y > 0 or line.y - below > _NAME_GAP:
            return
        if len(line.cells) != 1 or _TITLE in text or _DATE.search(text):
            return
        yield " ".join(line.text.split())
        below = line.y


def _to_date(text: str) -> date | None:
    try:
        return datetime.strptime(text, "%d/%m/%Y").date()
    except ValueError:
        return None


def _to_decimal(text: str) -> Decimal | None:
    text = text.replace("R$", "").replace(" ", "")
    if not _NUMBER.fullmatch(text):
        return None
    try:
        return Decimal(text.replace(".", "").replace(",", "."))
    except InvalidOperation:
        return None
