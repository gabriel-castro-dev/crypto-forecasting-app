"""Records exchanged between the news sources, the matcher and the job."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import NamedTuple

from app.market_data.models import Market
from app.news.topics import NewsTopic


class NewsKind(StrEnum):
    NEWS = "news"
    FILING = "filing"


class FilingType(StrEnum):
    """What a filing is, as far as the source tells: its content is never read."""

    MATERIAL_FACT = "material_fact"
    NOTICE = "notice"
    OTHER = "other"


class AssetKey(NamedTuple):
    market: Market
    symbol: str


@dataclass(frozen=True, slots=True)
class NewsItem:
    """One headline or filing, already cleaned by the adapter that read it.

    Attributes:
        published_at: UTC, to the second.
        time_known: ``False`` when the source informs only the day; ``published_at`` is then
            the start of that day in Brasília.
        filing_type: Only for filings.
        issuer_root: First four letters of the symbols of the company or fund.
        issuer_cnpj: Without punctuation.
    """

    source: str
    kind: NewsKind
    title: str
    url: str
    published_at: datetime
    time_known: bool = True
    filing_type: FilingType | None = None
    issuer_root: str | None = None
    issuer_cnpj: str | None = None


@dataclass(frozen=True, slots=True)
class LinkedItem:
    """An item with the market it belongs to and how each asset was recognized.

    ``topic`` and ``label``, the id of a word of ``config/topics.yml``, are only for headlines of
    B3: filings and crypto have none.
    """

    item: NewsItem
    market: Market
    assets: dict[AssetKey, str]
    topic: NewsTopic | None = None
    label: str | None = None
