"""Response schemas for news, official documents and strong price moves."""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict

from app.news.models import FilingType, NewsKind
from app.news.topics import NewsTopic


class _Row(BaseModel):
    model_config = ConfigDict(extra="ignore")


class NewsLabelOut(BaseModel):
    """The word in the colored square. ``id`` never changes; ``name`` is to be shown."""

    id: str
    name: str


class NewsItemOut(_Row):
    """A headline or an official document. ``title`` is plain text; the content is not kept.

    ``time_known=false``: the source informs only the day (CVM), and ``published_at`` is the
    midnight of that day in Brasília, so the screen shows the date without a time.

    ``topic`` is ``null`` in documents, in crypto and in headlines older than the
    classification. ``label`` exists only in ``economy``, ``world`` and ``market_close``.
    ``symbols``: assets the headline names; in the news of one asset or portfolio, only the
    ones of it. In ``analysts`` the title is somebody's opinion: show the newspaper with it.
    """

    id: int
    kind: NewsKind
    filing_type: Optional[FilingType] = None
    title: str
    source_name: str
    url: str
    published_at: datetime
    time_known: bool
    topic: Optional[NewsTopic] = None
    label: Optional[NewsLabelOut] = None
    symbols: list[str] = []


class LabelEffectOut(BaseModel):
    """What the person has that usually feels a subject: "Pode mexer com PETR4".

    It comes from a fixed table, never from reading the headline, and does not tell whether
    it is good or bad. ``papers`` are names of fixed income papers.
    """

    label: NewsLabelOut
    symbols: list[str]
    papers: list[str]


class LabelEffectsOut(BaseModel):
    """Labels without anything of the person are left out. With ``has_fixed_income``
    ``false``, the papers could not be read. Investment funds are never matched."""

    effects: list[LabelEffectOut]
    has_fixed_income: bool


class NewsPageOut(_Row):
    """Newest first. A title repeated in the page comes once, so ``items`` may be fewer than
    asked while there is a next page.

    ``updated_at`` is the last time any of the ``sources`` answered (``null`` before the
    first collection). ``next_before`` goes back in ``before`` as it came, and is ``null`` at
    the end.
    """

    items: list[NewsItemOut]
    updated_at: Optional[datetime] = None
    sources: list[str]
    next_before: Optional[str] = None


class MoveOut(_Row):
    """A session in which the asset moved away from its market.

    ``items`` came out between the previous close and the close of this session, documents
    first. It is closeness in time, never a cause. Bitcoin has no ``benchmark``.
    """

    session_date: date
    return_pct: float
    benchmark: Optional[Literal["IBOV", "BTC"]] = None
    benchmark_return_pct: Optional[float] = None
    is_latest_session: bool
    items: list[NewsItemOut]


class MoveHighlightOut(_Row):
    symbol: str
    session_date: date
    items_count: int


class MaterialFactOut(_Row):
    symbol: str
    published_at: datetime
    time_known: bool
    news_id: int


class NewsHighlightsOut(_Row):
    """What the home screen needs to know about the assets of one portfolio.

    ``moves``: only of the last session. ``material_facts``: published since the close before
    it, newest first.
    """

    moves: list[MoveHighlightOut]
    material_facts: list[MaterialFactOut]
