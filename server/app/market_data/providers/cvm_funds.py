"""CVM open data: registry of investment funds and the quota they publish every day."""

import csv
import io
import re
import zipfile
from collections.abc import Collection, Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation

import httpx

from app.market_data.http import get_bytes
from app.market_data.models import FundQuote, ListedFund, MarketDataError
from app.portfolio.b3_format import normalize

_REGISTRY_URL = "https://dados.cvm.gov.br/dados/FI/CAD/DADOS/registro_fundo_classe.zip"
_REGISTRY_FILE = "registro_classe.csv"
_QUOTES_URL = "https://dados.cvm.gov.br/dados/FI/DOC/INF_DIARIO/DADOS/inf_diario_fi_{:%Y%m}.zip"
_MAX_ARCHIVE_BYTES = 60 * 1024 * 1024
_MAX_FILE_BYTES = 400 * 1024 * 1024
# Os fundos do informe diário. FII, FIDC e FIP têm outros informes.
_FUND_TYPE = "Classes de Cotas de Fundos FIF"
_CNPJ = re.compile(r"[0-9A-Z]{12}\d{2}")


class CvmFunds:
    source = "cvm"

    def __init__(self, client: httpx.Client):
        self._client = client

    def list_funds(self) -> list[ListedFund]:
        """Open funds that a person can buy through a bank.

        Left out: exclusive funds, those for professional investors and those inside a
        pension plan, which nobody holds directly.
        """
        columns = {
            *("CNPJ_Classe", "Denominacao_Social", "Tipo_Classe", "Situacao", "Classificacao"),
            *("Classificacao_Anbima", "Tributacao_Longo_Prazo", "Exclusivo", "Publico_Alvo"),
        }
        with self._rows(_REGISTRY_URL, _REGISTRY_FILE, columns) as rows:
            funds = {}
            for row in rows:
                cnpj = _clean_cnpj(row["CNPJ_Classe"])
                name = " ".join(row["Denominacao_Social"].split())
                if (
                    row["Tipo_Classe"] == _FUND_TYPE
                    and row["Situacao"] == "Em Funcionamento Normal"
                    and row["Exclusivo"] != "S"
                    and row["Publico_Alvo"] != "Profissional"
                    and not normalize(row["Classificacao_Anbima"]).startswith("previdencia")
                    and cnpj
                    and name
                ):
                    funds[cnpj] = ListedFund(
                        cnpj=cnpj,
                        name=name[:200],
                        fund_class=row["Classificacao"] or None,
                        tax_rule=_tax_rule(name, row),
                    )
        if not funds:
            raise MarketDataError("Cadastro de fundos da CVM vazio")
        return list(funds.values())

    def fetch_quotes(self, month: date, cnpjs: Collection[str]) -> list[FundQuote]:
        """Quotas published in ``month`` for the given funds; the file has every fund."""
        columns = {"CNPJ_FUNDO_CLASSE", "ID_SUBCLASSE", "DT_COMPTC", "VL_QUOTA"}
        wanted, quotes = set(cnpjs), {}
        with self._rows(_QUOTES_URL.format(month), None, columns) as rows:
            for row in rows:
                cnpj = _clean_cnpj(row["CNPJ_FUNDO_CLASSE"])
                if cnpj not in wanted:
                    continue
                try:
                    quota = Decimal(row["VL_QUOTA"])
                    day = date.fromisoformat(row["DT_COMPTC"])
                except (InvalidOperation, ValueError):
                    raise MarketDataError("Formato inesperado do informe diário da CVM") from None
                # Fundo que ainda não informou de verdade aparece com cota zero.
                if quota > 0:
                    # Por chave: a CVM às vezes publica a mesma linha duas vezes.
                    quote = FundQuote(cnpj, (row["ID_SUBCLASSE"] or "")[:40], day, quota)
                    quotes[quote.cnpj, quote.subclass, quote.day] = quote
        return list(quotes.values())

    @contextmanager
    def _rows(self, url: str, member: str | None, columns: set[str]) -> Iterator[Iterator[dict]]:
        """Rows of a CSV inside a zip, read without unpacking it whole."""
        archive = get_bytes(self._client, url, max_bytes=_MAX_ARCHIVE_BYTES)
        try:
            with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
                info = bundle.getinfo(member) if member else bundle.infolist()[0]
                if info.file_size > _MAX_FILE_BYTES:
                    raise MarketDataError("Arquivo da CVM grande demais")
                with bundle.open(info) as table:
                    # Há nome de fundo com aspas soltas: elas não delimitam campo.
                    reader = csv.DictReader(
                        io.TextIOWrapper(table, "latin-1"), delimiter=";", quoting=csv.QUOTE_NONE
                    )
                    if not columns <= set(reader.fieldnames or ()):
                        raise MarketDataError("Formato inesperado do arquivo da CVM")
                    yield reader
        except (zipfile.BadZipFile, IndexError, KeyError, csv.Error, AttributeError):
            raise MarketDataError("Formato inesperado do arquivo da CVM") from None


def _clean_cnpj(text: str | None) -> str | None:
    # O cadastro grava como número e perde os zeros da esquerda.
    digits = re.sub(r"[^0-9A-Z]", "", (text or "").upper()).zfill(14)
    return digits if _CNPJ.fullmatch(digits) and digits.strip("0") else None


def _tax_rule(name: str, row: dict) -> str:
    """How gains are taxed, from what CVM informs. ``unknown`` when it does not tell the term."""
    words = normalize(name)
    if row["Classificacao"] == "Ações":
        return "stocks"
    # Lei 12.431: fundo incentivado de infraestrutura é isento para pessoa física.
    if "incentiv" in words or "incent " in words:
        return "exempt"
    if row["Tributacao_Longo_Prazo"] == "S" or "longo prazo" in words or " lp" in words:
        return "long_term"
    if row["Tributacao_Longo_Prazo"] == "N" or "curto prazo" in words:
        return "short_term"
    return "unknown"
