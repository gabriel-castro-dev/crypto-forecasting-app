"""Reads the Excel reports of B3 into transactions, without keeping the file."""

import hashlib
import io
import re
import zipfile
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from openpyxl import load_workbook

from app.market_data.calendar import trade_date_of
from app.portfolio import b3_format as b3
from app.portfolio.fixed_income import MovementKind, Paper, PaperMovement, ReportedValue
from app.portfolio.models import Transaction, TransactionKind, TransactionSource

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS = 20_000
_MAX_UNPACKED_BYTES = 20 * 1024 * 1024
# Tabela de textos: a única parte que o openpyxl carrega inteira.
_MAX_TEXTS_BYTES = 5 * 1024 * 1024
_MAX_COLUMNS = 40
_MAX_SHEETS = 20
_HEADER_SEARCH_ROWS = 15
_ROWS_SHOWN = 20
_OLDEST = date(1990, 1, 1)
_LATEST_MATURITY = date(2100, 12, 31)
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
class LeftOut:
    """Rows left out on purpose, for the same reason."""

    count: int = 0
    rows: list[int] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class PaperHolding:
    """A paper of the position. ``applied`` only exists for Tesouro."""

    code: str
    quantity: Decimal
    value: Decimal
    applied: Decimal | None

    def reported(self, day: date) -> ReportedValue:
        return ReportedValue(self.code, day, self.quantity, self.value)


@dataclass(slots=True)
class Statement:
    """Content of one report.

    Attributes:
        report: ``movements`` or ``position``.
        transactions: From Movimentação, with ``source_symbol`` and ``fingerprint``.
        holdings: From Posição, units by symbol.
        holdings_date: Day the position refers to.
        first_day, last_day: Period the movements cover.
        papers: Fixed income papers the rows mention, by code.
        paper_movements: Applications and redemptions, from Movimentação.
        paper_holdings: Papers held, from Posição, by code.
        left_out: Rows left out on purpose, by reason.
        rejected: Rows that need the person's attention.
    """

    report: str
    transactions: list[Transaction] = field(default_factory=list)
    holdings: dict[str, Decimal] = field(default_factory=dict)
    holdings_date: date | None = None
    first_day: date | None = None
    last_day: date | None = None
    papers: dict[str, Paper] = field(default_factory=dict)
    paper_movements: list[PaperMovement] = field(default_factory=list)
    paper_holdings: dict[str, PaperHolding] = field(default_factory=dict)
    left_out: dict[str, LeftOut] = field(default_factory=dict)
    rejected: list[RejectedRow] = field(default_factory=list)

    @property
    def ignored(self) -> int:
        return sum(entry.count for entry in self.left_out.values())

    def leave_out(self, reason: str, row: int) -> None:
        entry = self.left_out.setdefault(reason, LeftOut())
        entry.count += 1
        if len(entry.rows) < _ROWS_SHOWN:
            entry.rows.append(row)

    def add_paper(self, paper: Paper) -> None:
        known = self.papers.get(paper.code)
        self.papers[paper.code] = known.filled_with(paper) if known else paper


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
        f'"{file_name}" não é Excel. Envie o arquivo .xlsx de Movimentação da B3 '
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
                elif header.keys() >= b3.PAPERS_COLUMNS and b3.SYMBOL not in header:
                    report, read_row = "position", _read_paper_holding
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
    statement.transactions = list(_with_fingerprints(statement.transactions, _trade_content))
    statement.paper_movements = list(_with_fingerprints(statement.paper_movements, _paper_content))
    return statement


def _read_movement(statement: Statement, number: int, row: dict, today: date) -> None:
    symbol = b3.symbol_of(row[b3.PRODUCT])
    movement, direction = b3.movement_name(row[b3.MOVEMENT]), b3.normalize(row[b3.DIRECTION])
    day = _to_date(row[b3.DATE])
    if day is None or not _OLDEST <= day <= today + timedelta(days=5):
        statement.rejected.append(RejectedRow(number, "data inválida"))
        return
    statement.first_day = min(statement.first_day or day, day)
    statement.last_day = max(statement.last_day or day, day)

    quantity, price = _to_decimal(row[b3.QUANTITY]), _to_decimal(row[b3.UNIT_PRICE])
    total = _to_decimal(row[b3.TOTAL])
    if b3.is_paper(row[b3.PRODUCT]):
        _read_paper_movement(statement, number, row, day, (direction, movement))
        return
    if reason := _reason_to_leave_out(symbol, movement, has_value=bool(price or total)):
        statement.leave_out(reason, number)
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


def _reason_to_leave_out(symbol: str | None, movement: str, has_value: bool) -> str | None:
    if symbol is None:
        return b3.NOT_FOLLOWED
    if movement.endswith(b3.TRANSFERRED_SUFFIX):
        return b3.CUSTODY
    # Liquidação sem valor é devolução de empréstimo, não negócio.
    if movement == b3.SETTLEMENT and not has_value:
        return b3.LENDING
    return b3.IRRELEVANT.get(movement)


def _read_paper_movement(
    statement: Statement, number: int, row: dict, day: date, movement: tuple[str, str]
) -> None:
    paper = b3.paper_of(row[b3.PRODUCT])
    label = str(row[b3.MOVEMENT] or "sem tipo")[:60]
    if reason := b3.PAPER_IRRELEVANT.get(movement[1].removesuffix(b3.TRANSFERRED_SUFFIX)):
        statement.leave_out(reason, number)
        return
    if paper is None:
        statement.rejected.append(RejectedRow(number, "renda fixa sem código do papel"))
        return
    kind = b3.PAPER_MOVEMENTS.get(movement)
    if kind is None:
        # Amortização, incorporação de juros, repactuação: mudam o papel de outro jeito.
        statement.rejected.append(
            RejectedRow(number, f'{paper.code}: "{label}" ainda não é calculado pelo app')
        )
        return
    quantity, price = _to_decimal(row[b3.QUANTITY]), _to_decimal(row[b3.UNIT_PRICE])
    if (quantity or 0) < 0 or not (quantity or kind is MovementKind.INTEREST):
        statement.rejected.append(RejectedRow(number, f"{paper.code}: quantidade inválida"))
        return
    amount = _to_decimal(row[b3.TOTAL])
    if amount is None and price and quantity:
        amount = quantity * price
    if amount is None or amount <= 0 or (price or 0) < 0:
        statement.rejected.append(RejectedRow(number, f"{paper.code}: movimento sem valor"))
        return
    if paper.issuer is None:
        # Na aplicação, o nome do banco só aparece na coluna Instituição.
        paper = replace(paper, issuer=b3.issuer_of(row.get(b3.INSTITUTION)))
    statement.add_paper(paper)
    statement.paper_movements.append(
        PaperMovement(
            code=paper.code,
            kind=kind,
            movement_date=day,
            quantity=quantity or Decimal(0),
            unit_price=price,
            amount=amount.quantize(Decimal("0.01")),
            source=TransactionSource.MOVEMENTS.value,
        )
    )


def _read_paper_holding(statement: Statement, number: int, row: dict, _today: date) -> None:
    if row[b3.PRODUCT] is None:  # linha de total
        return
    paper = b3.paper_of(row[b3.PRODUCT], row.get(b3.PAPER_CODE))
    if paper is None:
        reason = "renda fixa sem código do papel" if b3.is_paper(row[b3.PRODUCT]) else None
        if reason:
            statement.rejected.append(RejectedRow(number, reason))
        else:
            statement.leave_out(b3.NOT_FOLLOWED, number)
        return
    quantity = _to_decimal(row[b3.QUANTITY])
    value = next((v for name in b3.PAPER_VALUES if (v := _to_decimal(row.get(name)))), None)
    if not quantity or quantity < 0 or not value or value < 0:
        statement.rejected.append(RejectedRow(number, f"{paper.code}: sem quantidade ou valor"))
        return
    statement.add_paper(
        replace(
            paper,
            issuer=b3.issuer_of(row.get(b3.ISSUER)) or paper.issuer,
            indexer=b3.indexer_of(row[b3.INDEXER]) or paper.indexer,
            issued_on=_known_date(row.get(b3.ISSUED_ON)),
            maturity_date=_known_date(row[b3.MATURITY]),
        )
    )
    applied, held = _to_decimal(row.get(b3.APPLIED)), statement.paper_holdings.get(paper.code)
    if held:  # o mesmo papel em duas corretoras vem em duas linhas
        quantity, value = quantity + held.quantity, value + held.value
        applied = applied + held.applied if applied and held.applied else None
    statement.paper_holdings[paper.code] = PaperHolding(paper.code, quantity, value, applied)


def _known_date(value: object) -> date | None:
    day = _to_date(value)
    return day if day and _OLDEST <= day <= _LATEST_MATURITY else None


def _read_holding(statement: Statement, number: int, row: dict, _today: date) -> None:
    if row[b3.SYMBOL] is None:  # linha de total
        return
    symbol = b3.symbol_of(row[b3.SYMBOL])
    quantity = _to_decimal(row[b3.QUANTITY])
    if symbol is None:
        statement.leave_out(b3.NOT_FOLLOWED, number)
    elif quantity is None or quantity < 0:
        statement.rejected.append(RejectedRow(number, f"{symbol}: quantidade inválida"))
    else:
        # O mesmo ativo em duas corretoras vem em duas linhas.
        statement.holdings[symbol] = statement.holdings.get(symbol, Decimal(0)) + quantity


def _trade_content(row: Transaction) -> tuple:
    return (
        *(row.source_symbol, row.kind.value, row.trade_date.isoformat()),
        *(row.quantity, row.price, row.amount),
    )


def _paper_content(row: PaperMovement) -> tuple:
    return (
        *(row.code, row.kind.value, row.movement_date.isoformat()),
        *(row.quantity, row.unit_price, row.amount),
    )


def _with_fingerprints[Row: (Transaction, PaperMovement)](
    rows: list[Row], content_of: Callable[[Row], tuple]
) -> Iterator[Row]:
    """Identify each row by its content and by how many equal rows came before it.

    Two equal purchases on one day are legitimate, and the count keeps both. The same rows
    in another file get the same fingerprints, because B3 always exports whole days.
    """
    seen: Counter[tuple] = Counter()
    for row in rows:
        content = tuple(
            value if isinstance(value, str) else "" if value is None else f"{value.normalize():f}"
            for value in content_of(row)
        )
        seen[content] += 1
        text = "|".join((*content, str(seen[content])))
        yield replace(row, fingerprint=hashlib.sha256(text.encode()).hexdigest())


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
