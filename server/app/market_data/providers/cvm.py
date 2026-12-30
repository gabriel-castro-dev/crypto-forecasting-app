"""CVM: payout notices of listed companies (IPE documents, a PDF form each)."""

import csv
import io
import logging
import re
import time
import zipfile
from collections.abc import Collection, Iterator
from datetime import date, datetime, timedelta
from decimal import Decimal

import httpx
from pypdf import PdfReader

from app.market_data.http import get_bytes
from app.market_data.models import CorporateEvent, EventType, MarketDataError, Notice, NoticeBatch

logger = logging.getLogger(__name__)

_INDEX_URL = "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/IPE/DADOS/ipe_cia_aberta_{year}.zip"
_DOCUMENT_URL = "https://www.rad.cvm.gov.br/ENET/frmDownloadDocumento.aspx?"
_CATEGORY = "Relatório Proventos"
# O índice sai uma vez por semana.
_INDEX_DELAY = timedelta(days=10)
# Metade dos pedidos à CVM volta sem o documento. Tenta algumas vezes cada um e volta depois
# aos que faltaram; espera, em segundos, antes de cada rodada.
_ATTEMPTS = 2
_ROUNDS = (0, 30, 60, 120)
_MAX_INDEX_BYTES = 500 * 1024 * 1024
_MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
_MAX_PAGES = 20

_DATES = re.compile(r"negociação com Direitos\s+(\d{2}/\d{2}/\d{4})\s+(\d{2}/\d{2}/\d{4})")
_NOTICE = re.compile(r"Data Envio\s+(\d+)\s+(\d+)\s+\d{2}/\d{2}/\d{4}")
# As colunas estreitas quebram ISIN e valor em duas linhas, então as linhas da tabela
# são lidas sem espaço nenhum. O valor tem sempre 11 casas decimais.
_ISIN = re.compile(r"BR[A-Z0-9]{9}\d(?=[\d.]+,)")
_ROW = re.compile(
    r"(?P<isin>BR[A-Z0-9]{9}\d)(?P<amount>[\d.]+,\d{11}).*?\d{4}(?:Sim|Não)"
    r"(?:AVista(?P<payment>\d{2}/\d{2}/\d{4})?|(?P<instalments>Parcelado))"
)
_INSTALMENT = re.compile(r"(\d{2}/\d{2}/\d{4})\s+(\d+[.,]\d+)")


class CvmPayoutNotices:
    source = "cvm"

    def __init__(self, client: httpx.Client, issuers: Collection[str], pause: float = 1):
        """
        Args:
            client: Without keep-alive; see ``_document``.
            issuers: CNPJs (without punctuation) whose notices matter.
            pause: Seconds between documents.
        """
        self._client = client
        self._issuers = set(issuers)
        self._pause = pause

    def fetch_notices(self, since: date) -> NoticeBatch:
        current: dict[str, tuple[int, Notice]] = {}
        pending = self._links(since)
        problems: dict[str, MarketDataError] = {}
        for wait in _ROUNDS:
            if not pending:
                break
            time.sleep(wait)
            for link in pending:
                try:
                    version, notice = parse_notice(self._document(link))
                except MarketDataError as error:
                    problems[link] = error
                else:
                    problems.pop(link, None)
                    if notice.ref not in current or version > current[notice.ref][0]:
                        current[notice.ref] = (version, notice)
                time.sleep(self._pause)
            pending = list(problems)
        for link, error in problems.items():
            logger.warning("Aviso da CVM ilegível: %s (%s)", error, link)
        return NoticeBatch(
            notices=[notice for _, notice in current.values()],
            failed=[link.partition("numProtocolo=")[2] for link in problems],
        )

    def _links(self, since: date) -> list[str]:
        """Documents to read; none while the index is the one read before ``since``."""
        first_delivery = since - _INDEX_DELAY
        links = []
        for generated_on, rows in delivered_documents(self._client, first_delivery, {_CATEGORY}):
            if generated_on < since:
                continue
            links += [
                row["Link_Download"]
                for row in rows
                if re.sub(r"\W", "", row["CNPJ_Companhia"]) in self._issuers
            ]
        return links

    def _document(self, link: str) -> bytes:
        """Download one PDF.

        Some CVM servers answer HTTP 200 with an empty page, and both the connection and
        the session cookie tie us to the same server, so each attempt starts over.
        """
        for _ in range(_ATTEMPTS):
            self._client.cookies.clear()
            content = get_bytes(self._client, link, max_bytes=_MAX_DOCUMENT_BYTES)
            if content.startswith(b"%PDF"):
                return content
            time.sleep(self._pause)
        raise MarketDataError("CVM respondeu sem o documento")


def delivered_documents(
    client: httpx.Client, since: date, categories: Collection[str]
) -> Iterator[tuple[date, list[dict]]]:
    """Generation date and rows of each yearly index with documents delivered from ``since``.

    Only rows of ``categories`` whose link is on the CVM site: the address comes from an
    external file.
    """
    today = date.today()
    for year in range(since.year, today.year + 1):
        try:
            archive = get_bytes(client, _INDEX_URL.format(year=year))
        except MarketDataError:
            if year == today.year and today.month == 1:  # o arquivo do ano novo demora
                logger.warning("Índice da CVM de %s ainda não publicado.", year)
                continue
            raise
        generated_on, rows = _read_index(archive, categories)
        yield (
            generated_on,
            [
                row
                for row in rows
                if row["Data_Entrega"] >= since.isoformat()
                and row["Link_Download"].startswith(_DOCUMENT_URL)
            ],
        )


def _read_index(archive: bytes, categories: Collection[str]) -> tuple[date, list[dict]]:
    """Generation date of the index and its rows of ``categories``."""
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
            member = bundle.infolist()[0]
            if member.file_size > _MAX_INDEX_BYTES:
                raise MarketDataError("Índice da CVM grande demais")
            with bundle.open(member) as table:
                reader = csv.DictReader(io.TextIOWrapper(table, "latin-1"), delimiter=";")
                rows = [row for row in reader if row["Categoria"] in categories]
                if not {"CNPJ_Companhia", "Data_Entrega", "Link_Download"} <= set(
                    reader.fieldnames or ()
                ):
                    raise MarketDataError("Formato inesperado do índice da CVM")
                return date(*member.date_time[:3]), rows
    except (zipfile.BadZipFile, IndexError, KeyError, csv.Error):
        raise MarketDataError("Formato inesperado do índice da CVM") from None


def parse_notice(pdf: bytes) -> tuple[int, Notice]:
    """Read the version and the content of a notice.

    The form does not tell dividend from JCP, so the type stays ``UNSPECIFIED``.
    """
    try:
        pages = PdfReader(io.BytesIO(pdf)).pages
        if len(pages) > _MAX_PAGES:
            raise MarketDataError("Aviso da CVM com páginas demais")
        text = "\n".join(page.extract_text() or "" for page in pages)
    except MarketDataError:
        raise
    except Exception as error:  # o pypdf levanta tipos variados em PDF malformado
        raise MarketDataError(f"PDF ilegível: {type(error).__name__}") from None
    return parse_notice_text(text)


def parse_notice_text(text: str) -> tuple[int, Notice]:
    header, dates = _NOTICE.search(text), _DATES.search(text)
    if not header or not dates:
        raise MarketDataError("Aviso da CVM fora do formulário conhecido")
    ref, version = header.groups()
    table, _, instalments = text[header.end() :].partition("Parcelamento")
    table = re.sub(r"\s+", "", table)
    rows = list(_ROW.finditer(table))
    if not rows or len(rows) != len(_ISIN.findall(table)):
        raise MarketDataError("Tabela do aviso da CVM não reconhecida")

    pending = [
        (_date(day), Decimal(amount.replace(",", ".")))
        for day, amount in _INSTALMENT.findall(instalments)
    ]
    events = []
    for row in rows:
        amount = Decimal(row["amount"].replace(".", "").replace(",", "."))
        payments = [(_date(row["payment"]) if row["payment"] else None, amount)]
        if row["instalments"]:
            payments = _take_instalments(pending, amount) or payments
        events += [
            CorporateEvent(
                event_type=EventType.UNSPECIFIED,
                amount=value,
                record_date=_date(dates[2]),
                payment_date=day,
                approved_on=_date(dates[1]),
                source=CvmPayoutNotices.source,
                source_ref=ref,
                isin=row["isin"],
            )
            for day, value in payments
            if value > 0
        ]
    return int(version), Notice(ref, tuple(events))


def _take_instalments(
    pending: list[tuple[date, Decimal]], total: Decimal
) -> list[tuple[date, Decimal]]:
    """Remove from ``pending`` the next instalments that add up to ``total``.

    The form lists the instalments of every row together, without saying whose they are.
    """
    for count in range(1, len(pending) + 1):
        if abs(sum(value for _, value in pending[:count]) - total) < Decimal("0.000001"):
            taken = pending[:count]
            del pending[:count]
            return taken
    return []


def _date(text: str) -> date:
    return datetime.strptime(text, "%d/%m/%Y").date()
