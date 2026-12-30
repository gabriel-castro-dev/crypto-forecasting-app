"""Reads and writes for news, filings and the state of their sources."""

import logging
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime

from postgrest.exceptions import APIError

from app.market_data.models import Market
from app.news.models import AssetKey, LinkedItem, NewsKind
from app.news.topics import NewsTopic
from app.repositories.base import BaseRepository
from app.repositories.errors import is_missing_column

logger = logging.getLogger(__name__)

# Só existem depois da 20261230210000_news_topics.sql; por isso as leituras pedem tudo.
_NEWS_TOPICS = {"topic", "label"}
_COLUMNS = "*"


@dataclass(frozen=True, slots=True)
class SourceState:
    last_success_at: datetime | None = None
    consecutive_failures: int = 0


@dataclass(frozen=True, slots=True)
class Cursor:
    """Last item of a page. The id breaks the tie between items of the same second."""

    published_at: datetime
    id: int


class NewsRepository(BaseRepository):
    _TABLE = "news_items"
    _LINKS = "news_item_assets"
    _SOURCES = "news_sources"

    # Coleta

    def source_states(self) -> dict[str, SourceState]:
        rows = self.supabase.table(self._SOURCES).select("*").execute().data
        return {
            row["source"]: SourceState(
                last_success_at=row["last_success_at"]
                and datetime.fromisoformat(row["last_success_at"]),
                consecutive_failures=row["consecutive_failures"],
            )
            for row in rows
        }

    def save_source(self, source: str, state: SourceState) -> None:
        self.supabase.table(self._SOURCES).upsert(
            {
                "source": source,
                "last_success_at": state.last_success_at and state.last_success_at.isoformat(),
                "consecutive_failures": state.consecutive_failures,
            },
            on_conflict="source",
        ).execute()

    def save(self, linked: Collection[LinkedItem]) -> int:
        """Store items and their links; return how many were not there yet.

        An item already stored keeps its id and gets the current title. Saving again also
        completes the links of a run that stopped halfway.
        """
        by_url = {each.item.url: each for each in linked}
        known = self._last_id()
        added = 0
        rows = [
            {
                "source": each.item.source,
                "kind": each.item.kind,
                "filing_type": each.item.filing_type,
                "market": each.market,
                "title": each.item.title,
                "url": url,
                "published_at": each.item.published_at.isoformat(),
                "time_known": each.item.time_known,
                "topic": each.topic,
                "label": each.label,
            }
            for url, each in by_url.items()
        ]
        for start in range(0, len(rows), self._UPSERT_BATCH_SIZE):
            stored = self._store(rows[start : start + self._UPSERT_BATCH_SIZE])
            added += sum(row["id"] > known for row in stored)
            links = [
                {
                    "news_item_id": row["id"],
                    "market": key.market,
                    "symbol": key.symbol,
                    "matched_by": matched_by,
                }
                for row in stored
                for key, matched_by in by_url[row["url"]].assets.items()
            ]
            self._upsert_in_batches(self._LINKS, links, on_conflict="news_item_id,market,symbol")
        return added

    def _store(self, rows: list[dict]) -> list[dict]:
        def upsert(batch: list[dict]) -> list[dict]:
            return self.supabase.table(self._TABLE).upsert(batch, on_conflict="url").execute().data

        try:
            return upsert(rows)
        except APIError as error:
            if not is_missing_column(error):
                raise
            logger.warning(
                "Notícias sem assunto: falta aplicar a migration 20261230210000_news_topics.sql."
            )
            return upsert([{k: v for k, v in row.items() if k not in _NEWS_TOPICS} for row in rows])

    def _last_id(self) -> int:
        rows = (
            self.supabase.table(self._TABLE).select("id").order("id", desc=True).limit(1).execute()
        ).data
        return rows[0]["id"] if rows else 0

    def filings_since(self, source: str, start: datetime) -> list[dict]:
        """Filings of one source with their ``symbols``, oldest first."""
        return self._read_all(
            lambda query: (
                query.eq("source", source)
                .eq("kind", NewsKind.FILING)
                .gte("published_at", start.isoformat())
            )
        )

    def delete_before(self, cutoff: datetime) -> None:
        self.supabase.table(self._TABLE).delete().lt("published_at", cutoff.isoformat()).execute()

    # Leitura

    def list_for_asset(self, key: AssetKey, limit: int, before: Cursor | None) -> list[dict]:
        """Items about one asset, newest first."""
        return self.list_for_symbols(key.market, [key.symbol], limit, before)

    def list_headlines(
        self,
        market: Market,
        limit: int,
        before: Cursor | None,
        topics: Collection[NewsTopic] = (),
    ) -> list[dict]:
        """Headlines of one market, or of some of its topics, newest first, without filings.

        Each one carries the ``symbols`` it is about, which may be none.
        """
        query = (
            self.supabase.table(self._TABLE)
            .select(f"{_COLUMNS},{self._LINKS}(symbol)")
            .eq("market", market)
            .eq("kind", NewsKind.NEWS)
        )
        if topics:
            query = query.in_("topic", sorted(topics))
        return [_with_symbols(row) for row in self._page(query, limit, before)]

    def list_for_symbols(
        self, market: Market, symbols: Collection[str], limit: int, before: Cursor | None
    ) -> list[dict]:
        """Items about any of ``symbols``, newest first, each with the ones it is about."""
        if not symbols:
            return []
        query = (
            self.supabase.table(self._TABLE)
            .select(f"{_COLUMNS},{self._LINKS}!inner(symbol)")
            .eq(f"{self._LINKS}.market", market)
            .in_(f"{self._LINKS}.symbol", sorted(symbols))
        )
        return [_with_symbols(row) for row in self._page(query, limit, before)]

    def closing_headlines(self, start: datetime, end: datetime, limit: int) -> list[dict]:
        """What newspapers wrote about the B3 session between two instants, newest first."""
        rows = (
            self.supabase.table(self._TABLE)
            .select(f"{_COLUMNS},{self._LINKS}(symbol)")
            .eq("topic", NewsTopic.MARKET_CLOSE)
            .gte("published_at", start.isoformat())
            .lt("published_at", end.isoformat())
            .order("published_at", desc=True)
            .order("id", desc=True)
            .limit(limit)
            .execute()
        ).data
        return [_with_symbols(row) for row in rows]

    def recent_headlines(self, market: Market, start: datetime, limit: int) -> list[dict]:
        """Headlines of one market since ``start``, with the ``symbols`` each one is about,
        which may be none. Newest first, in one read."""
        rows = (
            self.supabase.table(self._TABLE)
            .select(f"{_COLUMNS},{self._LINKS}(symbol)")
            .eq("market", market)
            .eq("kind", NewsKind.NEWS)
            .gte("published_at", start.isoformat())
            .order("published_at", desc=True)
            .order("id", desc=True)
            .limit(limit)
            .execute()
        ).data
        return [_with_symbols(row) for row in rows]

    def published_between(
        self, market: Market, symbols: Collection[str], start: datetime, end: datetime
    ) -> list[dict]:
        """Items about any of ``symbols`` after ``start`` and up to ``end``, oldest first.

        Each one carries the ``symbols`` it is about, among the ones asked for.
        """
        if not symbols:
            return []
        return self._read_all(
            lambda query: (
                query.eq(f"{self._LINKS}.market", market)
                .in_(f"{self._LINKS}.symbol", sorted(symbols))
                .gt("published_at", start.isoformat())
                .lte("published_at", end.isoformat())
            )
        )

    @staticmethod
    def _page(query, limit: int, before: Cursor | None) -> list[dict]:
        if before:
            instant = before.published_at.isoformat()
            query = query.or_(
                f'published_at.lt."{instant}",and(published_at.eq."{instant}",id.lt.{before.id})'
            )
        ordered = query.order("published_at", desc=True).order("id", desc=True)
        return ordered.limit(limit).execute().data

    def _read_all(self, narrow) -> list[dict]:
        rows = self._fetch_all(
            lambda: (
                narrow(
                    self.supabase.table(self._TABLE).select(
                        f"{_COLUMNS},{self._LINKS}!inner(symbol)"
                    )
                )
                .order("published_at")
                .order("id")
            )
        )
        return [_with_symbols(row) for row in rows]


def _with_symbols(row: dict) -> dict:
    return row | {"symbols": {link["symbol"] for link in row[NewsRepository._LINKS]}}
