"""The news sources in use and how to build each one."""

from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import httpx
import yaml

from app.market_data.models import Market
from app.news.ports import NewsProvider
from app.news.providers.b3_plantao import B3Filings
from app.news.providers.cvm_ipe import CvmFilings
from app.news.providers.rss import RssFeed
from app.news.topics import TopicRules

_CONFIG = Path(__file__).parent / "config"


@dataclass(frozen=True, slots=True)
class Source:
    """One entry of ``config/sources.yml``."""

    id: str
    name: str
    kind: str
    markets: tuple[Market, ...]
    enabled: bool
    url: str = ""
    link_host: str = ""
    max_pages: int = 1

    def build(self, client: httpx.Client) -> NewsProvider:
        if self.kind == "b3":
            return B3Filings(client)
        if self.kind == "cvm":
            return CvmFilings(client)
        return RssFeed(self.id, self.url, self.link_host, client, self.max_pages)


@lru_cache(maxsize=1)
def all_sources() -> tuple[Source, ...]:
    """Every configured source, on or off."""
    return tuple(
        Source(**entry | {"markets": tuple(Market(market) for market in entry["markets"])})
        for entry in _load("sources.yml")["sources"]
    )


def source_name(source_id: str) -> str:
    """Name of a source for the person; an old one, already removed, goes by its id."""
    return next((source.name for source in all_sources() if source.id == source_id), source_id)


@lru_cache(maxsize=1)
def company_names() -> Mapping:
    return _load("aliases.yml")


@lru_cache(maxsize=1)
def topic_rules() -> TopicRules:
    return TopicRules(_load("topics.yml"))


def _load(name: str) -> dict:
    return yaml.safe_load((_CONFIG / name).read_text("utf-8"))
