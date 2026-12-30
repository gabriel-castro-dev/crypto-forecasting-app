"""CVM: documents delivered by listed companies, from the weekly open-data index."""

import re
from datetime import datetime, timedelta, timezone

import httpx

from app.market_data.models import MarketDataError
from app.market_data.providers.cvm import delivered_documents
from app.news.models import FilingType, NewsItem, NewsKind
from app.news.text import clean_title, safe_url

_BRASILIA = timezone(timedelta(hours=-3))
# O índice sai uma vez por semana.
_INDEX_DELAY = timedelta(days=10)
_CATEGORIES = {
    "Fato Relevante": FilingType.MATERIAL_FACT,
    "Comunicado ao Mercado": FilingType.NOTICE,
    "Aviso aos Acionistas": FilingType.NOTICE,
}


class CvmFilings:
    source = "cvm"

    def __init__(self, client: httpx.Client):
        self._client = client

    def fetch(self, since: datetime) -> list[NewsItem]:
        first_delivery = (since - _INDEX_DELAY).astimezone(_BRASILIA).date()
        try:
            items = [
                _item(row)
                for _, rows in delivered_documents(self._client, first_delivery, set(_CATEGORIES))
                for row in rows
            ]
        except (KeyError, ValueError):
            raise MarketDataError("Formato inesperado do índice da CVM") from None
        return [item for item in items if item]


def _item(row: dict) -> NewsItem | None:
    url = safe_url(row["Link_Download"], "www.rad.cvm.gov.br", keep_query=True)
    if url is None:
        return None
    delivered = datetime.strptime(row["Data_Entrega"], "%Y-%m-%d").replace(tzinfo=_BRASILIA)
    return NewsItem(
        source=CvmFilings.source,
        kind=NewsKind.FILING,
        title=clean_title(row["Assunto"]) or row["Categoria"].capitalize(),
        url=url,
        published_at=delivered.astimezone(timezone.utc),
        time_known=False,
        filing_type=_CATEGORIES[row["Categoria"]],
        issuer_cnpj=re.sub(r"\W", "", row["CNPJ_Companhia"]),
    )
