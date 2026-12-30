"""B3: headlines of the documents that companies and funds deliver ("Plantão de Notícias")."""

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx

from app.market_data.http import get_json
from app.market_data.models import MarketDataError
from app.news.models import FilingType, NewsItem, NewsKind
from app.news.text import clean_title

_URL = "https://sistemasweb.b3.com.br/PlantaoNoticias/Noticias/"
_AGENCY = 18
_BRASILIA = timezone(timedelta(hours=-3))
_MAX_PERIOD = timedelta(days=30)  # limite da própria consulta

# "FII HEDGEBS (HGBS) 08.431.747/0001-06 - Fato Relevante - 29/12/2026"
# "TENDA (TEND-NM) - Fato Relevante - 28/12/26 (N)"
_HEADLINE = re.compile(
    r"^.+? \((?P<root>[A-Z0-9]{4})(?:-[A-Z0-9]{1,3})?\)"
    r"(?:\s*\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})?\s*(?:-\s*)?(?P<subject>.+)$"
)
_TRAILING_DATE = re.compile(r"\s*-\s*\d{2}/\d{2}/\d{2,4}.*$")
# Papéis de crédito do mesmo emissor e a carteira diária dos ETFs: mais da metade do total.
_NOISE = re.compile(r"(CRI|CRA|OTS|DEB\w*) E:|Dados diarios", re.IGNORECASE)

# A B3 escreve sem acento; aqui, os assuntos mais comuns.
_TITLES = {
    "fato relevante": "Fato relevante",
    "outros comunicados ao mercado": "Comunicado ao mercado",
    "aviso aos acionistas": "Aviso aos acionistas",
    "aviso aos cotistas": "Aviso aos cotistas",
    "apresentacao a analistas/agentes mercado": "Apresentação a analistas e ao mercado",
    "esclarecimentos de questionamentos cvm/b3": "Resposta a perguntas da CVM ou da B3",
    "aquisicao de participacao acionaria": "Aquisição de participação acionária",
    "alienacao de participacao acionaria": "Venda de participação acionária",
    "relatorio gerencial": "Relatório gerencial",
    "ata reuniao do conselho de administracao": "Ata de reunião do conselho de administração",
    "transacao entre partes relacionadas": "Transação entre partes relacionadas",
}

# O que a CVM reúne em "Comunicado ao Mercado" e "Aviso aos Acionistas".
_NOTICES = (
    "outros comunicados ao mercado",
    "comunicado ao mercado",
    "aviso aos acionistas",
    "aviso aos cotistas",
    "apresentacao a analistas",
    "esclarecimentos",
    "aquisicao de participacao",
    "alienacao de participacao",
)


class B3Filings:
    source = "b3"

    def __init__(self, client: httpx.Client):
        self._client = client

    def fetch(self, since: datetime) -> list[NewsItem]:
        now = datetime.now(timezone.utc)
        first = max(since, now - _MAX_PERIOD).astimezone(_BRASILIA).date()
        rows = get_json(
            self._client,
            f"{_URL}ListarTitulosNoticias",
            {
                "agencia": _AGENCY,
                "palavra": "",
                "dataInicial": first.isoformat(),
                "dataFinal": now.astimezone(_BRASILIA).date().isoformat(),
            },
        )
        try:
            items = [_item(row["NwsMsg"]) for row in rows]
        except (KeyError, TypeError, ValueError):
            raise MarketDataError("Formato inesperado do Plantão da B3") from None
        return [item for item in items if item and item.published_at >= since]


def _item(row: dict) -> NewsItem | None:
    """One document; ``None`` for what is not about a company or a fund."""
    published = datetime.strptime(row["dateTime"], "%Y-%m-%d %H:%M:%S")
    headline = _HEADLINE.match(clean_title(row["headline"]) or "")
    if not headline or _NOISE.match(headline["subject"]):
        return None
    subject = _TRAILING_DATE.sub("", headline["subject"]).strip()
    query = {"idNoticia": int(row["id"]), "agencia": _AGENCY, "dataNoticia": published}
    return NewsItem(
        source=B3Filings.source,
        kind=NewsKind.FILING,
        title=_TITLES.get(subject.lower(), subject),
        url=f"{_URL}Detail?{urlencode(query)}",
        published_at=published.replace(tzinfo=_BRASILIA).astimezone(timezone.utc),
        filing_type=_filing_type(subject.lower()),
        issuer_root=headline["root"],
    )


def _filing_type(subject: str) -> FilingType:
    if subject.startswith("fato relevante"):
        return FilingType.MATERIAL_FACT
    if subject.startswith(_NOTICES):
        return FilingType.NOTICE
    return FilingType.OTHER
