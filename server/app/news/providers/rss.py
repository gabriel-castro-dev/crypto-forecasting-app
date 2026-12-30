"""News outlets that publish an RSS 2.0 feed."""

import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx
from defusedxml import DefusedXmlException
from defusedxml.ElementTree import ParseError, fromstring

from app.market_data.http import get_bytes
from app.market_data.models import MarketDataError
from app.news.models import NewsItem, NewsKind
from app.news.text import clean_title, safe_url

_MAX_FEED_BYTES = 5 * 1024 * 1024
_MAX_ITEMS_PER_PAGE = 500


class RssFeed:
    """Reads only title, link and date, and never opens the links."""

    def __init__(
        self,
        source: str,
        url: str,
        link_host: str,
        client: httpx.Client,
        max_pages: int = 1,
        pause: float = 1,
    ):
        """
        Args:
            link_host: The only site accepted in the links.
            max_pages: Above 1, asks for older pages with ``?paged=N`` (WordPress).
            pause: Seconds between pages.
        """
        self.source = source
        self._url = url
        self._link_host = link_host
        self._client = client
        self._max_pages = max_pages
        self._pause = pause

    def fetch(self, since: datetime) -> list[NewsItem]:
        items: list[NewsItem] = []
        for page in range(1, self._max_pages + 1):
            if page > 1:
                time.sleep(self._pause)
            params = {"paged": page} if page > 1 else None
            content = get_bytes(self._client, self._url, params, max_bytes=_MAX_FEED_BYTES)
            read = self._parse(content)
            if not read:
                raise MarketDataError(f"Nenhuma notícia legível no feed de {self.source}")
            items += [item for item in read if item.published_at >= since]
            if min(item.published_at for item in read) < since:
                break
        return items

    def _parse(self, content: bytes) -> list[NewsItem]:
        try:
            # O defusedxml recusa entidades: um feed não lê arquivos nem enche a memória.
            entries = fromstring(content).findall("./channel/item")
        except (ParseError, DefusedXmlException, ValueError) as error:
            problem = type(error).__name__
            raise MarketDataError(f"XML inválido em {self.source}: {problem}") from None
        read = (self._item(entry) for entry in entries[:_MAX_ITEMS_PER_PAGE])
        return [item for item in read if item]

    def _item(self, entry) -> NewsItem | None:
        title = clean_title(entry.findtext("title"))
        url = safe_url(entry.findtext("link"), self._link_host)
        published_at = _instant(entry.findtext("pubDate"))
        if not (title and url and published_at):
            return None
        return NewsItem(self.source, NewsKind.NEWS, title, url, published_at)


def _instant(text: str | None) -> datetime | None:
    try:
        parsed = parsedate_to_datetime(text or "")
        # "-0000" quer dizer UTC sem dizer o fuso de quem publicou, e vem sem fuso.
        aware = parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        return aware.astimezone(timezone.utc).replace(microsecond=0)
    except (ValueError, OverflowError):
        return None
