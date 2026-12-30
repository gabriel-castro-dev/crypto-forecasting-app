"""Reads the Excel reports of B3 into transactions, without keeping the file."""

import hashlib
import io
import re
import zipfile
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from openpyxl import load_workbook

from app.market_data.calendar import trade_date_of
from app.portfolio import b3_format as b3
from app.portfolio.models import Transaction, TransactionKind, TransactionSource

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS = 20_000
_MAX_UNPACKED_BYTES = 20 * 1024 * 1024
# Tabela de textos: a única parte que o openpyxl carrega inteira.
_MAX_TEXTS_BYTES = 5 * 1024 * 1024
_MAX_COLUMNS = 40
_MAX_SHEETS = 20
_HEADER_SEARCH_ROWS = 15
_OLDEST = date(1990, 1, 1)
_LARGEST = Decimal("1e11")
# Data em que o arquivo foi baixado: "posicao-2026-12-30-10-15-00.xlsx".
_DATE_IN_NAME = re.compile(r"(20\d{2})-(\d{2})-(\d{2})")


class StatementError(Exception):
    """The file cannot be used; the message is shown to the person."""


@dataclass(frozen=True, slots=True)
class RejectedRow:
    """A row that looked useful but could not be understood."""

    row: int
    reason: str


@dataclass(slots=True)
class Statement:
    """Content of one report.

    Attributes:
        report: ``movements`` or ``position``.
        transactions: From Movimentação, with ``source_symbol`` and ``fingerprint``.
        holdings: From Posição, units by symbol.
        holdings_date: Day the position refers to.
        first_day, last_day: Period the movements cover.
        ignored: Rows left out on purpose, such as fixed income.
        rejected: Rows that need the person's attention.
    """

    report: str
    transactions: list[Transaction] = field(default_factory=list)
    holdings: dict[str, Decimal] = field(default_factory=dict)
    holdings_date: date | None = None
    first_day: date | None = None
    last_day: date | None = None
    ignored: int = 0
    rejected: list[RejectedRow] = field(default_factory=list)


def read_statement(file_name: str, content: bytes, today: date) -> Statement:
    """Read one ``.xlsx`` report.

    Raises:
        StatementError: When the file is too large, is not Excel or has another layout.
    """
    _check_package(file_name, content)
    try:
        # read_only lê linha a linha. Sem data_only, a fórmula chega como texto e é ignorada.
        workbook = load_workbook(io.BytesIO(content), read_only=True, keep_links=False)
    except Exception:
        raise StatementError(_not_excel(file_name)) from None
    try:
        return _read_workbook(file_name, workbook, today)
    except StatementError:
        raise
    except Exception:
        # XML malformado só aparece durante a leitura das linhas.
        raise StatementError(
            f'Não conseguimos ler "{file_name}". Baixe o arquivo de novo.'
        ) from None
    finally:
        workbook.close()


def _check_package(file_name: str, content: bytes) -> None:
    if len(content) > MAX_FILE_BYTES:
        raise StatementError(
            f'"{file_name}" passa de 5 MB. Baixe períodos menores e envie todos juntos.'
        )
    if not file_name.lower().endswith(".xlsx"):
        raise StatementError(_not_excel(file_name))
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as package:
            entries = package.infolist()
    except (zipfile.BadZipFile, ValueError, NotImplementedError):
        raise StatementError(_not_excel(file_name)) from None
    # O zipfile nunca entrega mais bytes do que o tamanho declarado aqui.
    texts = sum(e.file_size for e in entries if "sharedstrings" in e.filename.lower())
    unpacked = sum(entry.file_size for entry in entries)
    if unpacked > _MAX_UNPACKED_BYTES or texts > _MAX_TEXTS_BYTES or len(entries) > 200:
        raise StatementError(
            f'"{file_name}" é grande demais por dentro. Baixe períodos menores e envie todos juntos.'
        )
    if any("vbaproject" in entry.filename.lower() for entry in entries):
        raise StatementError(_not_excel(file_name))


def _not_excel(file_name: str) -> str:
    return (
        f'Não conseguimos usar "{file_name}". Envie o Excel (.xlsx) de Movimentação da B3 '
        "ou o PDF do extrato de fundos do Inter."
    )


def _read_workbook(file_name: str, workbook, today: date) -> Statement:
    statement: Statement | None = None
    total_rows, trades_report = 0, False
    for sheet in workbook.worksheets[:_MAX_SHEETS]:
        # A B3 declara só a célula A1 como área usada; sem isto, só ela seria lida.
        sheet.reset_dimensions()
        columns: dict[str, int] | None = None
        read_row = _read_movement
        for number, cells in enumerate(
            sheet.iter_rows(max_col=_MAX_COLUMNS, values_only=True), start=1
        ):
            total_rows += 1
            if total_rows > MAX_ROWS:
                raise StatementError(
                    f'"{file_name}" passa de {MAX_ROWS} linhas. '
                    "Baixe períodos menores e envie todos juntos."
                )
            if columns is None:
                if number > _HEADER_SEARCH_ROWS:
                    break
                header = {b3.normalize(cell): i for i, cell in enumerate(cells) if cell}
                trades_report |= header.keys() >= b3.TRADES_COLUMNS
                if header.keys() >= b3.MOVEMENTS_COLUMNS:
                    report, read_row = "movements", _read_movement
                elif header.keys() >= b3.POSITION_COLUMNS and not trades_report:
                    report, read_row = "position", _read_holding
                else:
                    continue
                columns = header
                statement = statement or Statement(report)
                if statement.report != report:
                    raise StatementError(f'"{file_name}" mistura dois relatórios da B3.')
                continue
            values = {name: _clean(cells[i]) for name, i in columns.items() if i < len(cells)}
            if any(value is not None for value in values.values()):
                read_row(statement, number, values, today)

    if statement is None:
        if trades_report:
            raise StatementError(
                f'"{file_name}" é o relatório de Negociação. Baixe o de Movimentação, em Extratos.'
            )
        raise StatementError(
            f'Não reconhecemos as colunas de "{file_name}". '
            "Baixe de novo em Extratos, Movimentação."
        )
    if statement.report == "position":
        statement.holdings_date = _date_in_name(file_name, today)
    statement.transactions = list(_with_fingerprints(statement.transactions))
    return statement


def _read_movement(statement: Statement, number: int, row: dict, today: date) -> None:
    symbol = b3.symbol_of(row[b3.PRODUCT])
    movement, direction = b3.normalize(row[b3.MOVEMENT]), b3.normalize(row[b3.DIRECTION])
    day = _to_date(row[b3.DATE])
    if day is None or not _OLDEST <= day <= today + timedelta(days=5):
        statement.rejected.append(RejectedRow(number, "data inválida"))
        return
    statement.first_day = min(statement.first_day or day, day)
    statement.last_day = max(statement.last_day or day, day)

    quantity, price = _to_decimal(row[b3.QUANTITY]), _to_decimal(row[b3.UNIT_PRICE])
    total = _to_decimal(row[b3.TOTAL])
    if (
        symbol is None  # renda fixa, Tesouro, opção, futuro, direito
        or movement in b3.IRRELEVANT
        or movement.endswith(b3.TRANSFERRED_SUFFIX)
        # Liquidação sem valor é devolução de empréstimo, não negócio.
        or (movement == b3.SETTLEMENT and not price and not total)
    ):
        statement.ignored += 1
        return

    if movement == b3.SETTLEMENT and direction in (b3.CREDIT, b3.DEBIT):
        kind = TransactionKind.BUY if direction == b3.CREDIT else TransactionKind.SELL
    elif movement in b3.CREDITS and direction == b3.CREDIT:
        kind = b3.CREDITS[movement]
    else:
        # Incorporação, cisão, estorno: dizer que não sabemos é melhor que adivinhar.
        label = str(row[b3.MOVEMENT] or "sem tipo")[:60]
        statement.rejected.append(
            RejectedRow(number, f'{symbol}: "{label}" ainda não é calculado pelo app')
        )
        return

    if not quantity or quantity < 0:
        statement.rejected.append(RejectedRow(number, f"{symbol}: quantidade inválida"))
        return
    amount = None
    if kind.is_cash:
        # A B3 informa o valor creditado, já com o imposto do JCP descontado.
        amount = total if total is not None else price and (quantity * price)
        if amount is None:
            statement.rejected.append(RejectedRow(number, f"{symbol}: provento sem valor"))
            return
        amount = amount.quantize(Decimal("0.01"))
    elif kind in (TransactionKind.BUY, TransactionKind.SELL):
        # O preço unitário do arquivo é arredondado; o total é o que foi pago.
        price = (total / quantity).quantize(Decimal("1e-8")) if total else price
        if price is None:
            statement.rejected.append(RejectedRow(number, f"{symbol}: negócio sem valor"))
            return
    statement.transactions.append(
        Transaction(
            asset_id=None,
            source_symbol=symbol,
            kind=kind,
            trade_date=trade_date_of(day) if movement == b3.SETTLEMENT else day,
            quantity=quantity,
            price=price,
            amount=amount,
            source=TransactionSource.MOVEMENTS,
        )
    )


def _read_holding(statement: Statement, number: int, row: dict, _today: date) -> None:
    if row[b3.SYMBOL] is None:  # linha de total
        return
    symbol = b3.symbol_of(row[b3.SYMBOL])
    quantity = _to_decimal(row[b3.QUANTITY])
    if symbol is None:
        statement.ignored += 1
    elif quantity is None or quantity < 0:
        statement.rejected.append(RejectedRow(number, f"{symbol}: quantidade inválida"))
    else:
        # O mesmo ativo em duas corretoras vem em duas linhas.
        statement.holdings[symbol] = statement.holdings.get(symbol, Decimal(0)) + quantity


def _with_fingerprints(transactions: list[Transaction]) -> Iterator[Transaction]:
    """Identify each row by its content and by how many equal rows came before it.

    Two equal purchases on one day are legitimate, and the count keeps both. The same rows
    in another file get the same fingerprints, because B3 always exports whole days.
    """
    seen: Counter[tuple] = Counter()
    for transaction in transactions:
        content = (
            transaction.source_symbol,
            transaction.kind.value,
            transaction.trade_date.isoformat(),
            *(
                "" if value is None else format(value.normalize(), "f")
                for value in (transaction.quantity, transaction.price, transaction.amount)
            ),
        )
        seen[content] += 1
        text = "|".join((*content, str(seen[content])))
        yield replace(transaction, fingerprint=hashlib.sha256(text.encode()).hexdigest())


def _clean(value: object) -> object:
    """Empty cells, ``-`` and formulas carry no value."""
    if isinstance(value, str):
        value = value.strip()
        return None if value in ("", "-") or value.startswith("=") else value
    return value


def _to_decimal(value: object) -> Decimal | None:
    """Number from a numeric cell or from Brazilian text such as ``R$ 1.234,56``."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str):
        text = value.replace("R$", "").replace("\xa0", "").replace(" ", "")
        value = text.replace(".", "").replace(",", ".") if "," in text else text
    elif not isinstance(value, (int, float)):
        return None
    try:
        number = Decimal(str(value))
        if not number.is_finite() or abs(number) >= _LARGEST:
            return None
        return number.quantize(Decimal("1e-8"))
    except InvalidOperation:
        return None


def _to_date(value: object) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value).strip()[:10], "%d/%m/%Y").date()
    except ValueError:
        return None


def _date_in_name(file_name: str, today: date) -> date:
    """Day the position was downloaded, taken from the name B3 gives to the file."""
    match = _DATE_IN_NAME.search(file_name)
    try:
        day = date(*map(int, match.groups())) if match else today
    except ValueError:
        return today
    return min(day, today)
