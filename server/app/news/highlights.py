"""The few headlines worth the bell of one person.

A story is a group of headlines on the same subject, by any newspaper. It is worth telling
when it is about something the person has and either two newspapers told it or the asset is a
large part of what they have, or it is a payout; or when it is about the whole market and two
newspapers told it. Opinion and what only the AI model kept never enter.
In each day the most told ones come first, then the ones about the heaviest asset.
"""

import re
import unicodedata
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from enum import StrEnum

from app.news.sources import topic_rules
from app.news.topics import NewsTopic

MAX_PER_DAY = 2
# A história seguinte sobre o mesmo assunto, no dia seguinte, já é outra notícia.
STORY_LENGTH = timedelta(hours=24)
_HEAVY = 0.10
_SAME_WORDS = 0.5
# Título com mais empresas que isto é uma lista, não uma notícia sobre alguma delas.
_MAX_COMPANIES = 3
_BRASILIA = timezone(timedelta(hours=-3))
# Os da mesma redação valem, juntos, um jornal.
_PUBLISHER = {"valor-investe": "valor", "agencia-brasil-mundo": "agencia-brasil"}

_WORD = re.compile(r"\w+")
_COMMON_WORDS = frozenset(
    "a o as os um uma de da do das dos em na no nas nos por para com sem sob sobre ate e ou que "
    "se ao aos mais menos apos diz veja hoje".split()
)
# Texto de jornal que diz o que fazer com o dinheiro não entra no sino.
_ADVICE = re.compile(
    r"\b(recomend\w+|compr(?:e|ar|em)|venda ações|preços?[- ]alvo|"
    r"vale a pena|onde investir|como investir|hora de|melhores|top picks?|day ?trade|"
    r"ações para|oportunidades?)\b",
    re.IGNORECASE,
)


class Topic(StrEnum):
    """What is about the market as a whole and reaches people without a single share. The
    first one that fits is the one of the headline."""

    TAX = "tax"
    RATES = "rates"
    INFLATION = "inflation"
    EXCHANGE = "exchange"
    OIL = "oil"
    WAR = "war"


_TOPICS = {
    Topic.TAX: re.compile(
        r"\b(come-cotas|(?:imposto|tribut\w+|isen\w+|IOF)\b.*\b(?:investimentos?|renda fixa|LCI|"
        r"LCA|CDBs?|fundos|FIIs?|ações|dividendos|JCP|Tesouro Direto))\b",
        re.IGNORECASE,
    ),
    Topic.RATES: re.compile(r"\b(Selic|Copom|CDI)\b", re.IGNORECASE),
    Topic.INFLATION: re.compile(r"\b(inflação|IPCA)\b", re.IGNORECASE),
    Topic.EXCHANGE: re.compile(r"\b(Ibovespa|bolsa brasileira)\b", re.IGNORECASE),
    Topic.OIL: re.compile(r"\b(petróleo|Brent|Opep)\b", re.IGNORECASE),
}


def _topic(row: dict, topics: Collection[Topic]) -> Topic | None:
    found = next(
        (t for t, pattern in _TOPICS.items() if t in topics and pattern.search(row["title"])), None
    )
    # "Ataque" e "guerra" também são de outros assuntos: vale o rótulo dado na coleta.
    if found is None and Topic.WAR in topics and row.get("label") == Topic.WAR:
        return Topic.WAR
    return found


@dataclass(slots=True)
class Story:
    """Headlines on one subject.

    Attributes:
        rows: As stored, oldest first; the first one is the one to show.
        is_payout: A company the person has announced a payout.
        symbol: Heaviest asset of the person in it; ``None`` when it is about the market.
    """

    rows: list[dict]
    published_at: datetime
    symbols: set[str]
    topic: Topic | None
    words: frozenset[str]
    is_payout: bool = False
    symbol: str | None = None
    weight: float = 0.0
    publishers: set[str] = field(default_factory=set)

    @property
    def day(self) -> date:
        return self.published_at.astimezone(_BRASILIA).date()


def main_stories(
    headlines: Iterable[dict],
    weights: Mapping[str, float],
    since: Mapping[str, date],
    topics: Collection[Topic],
    start: date,
) -> list[Story]:
    """Up to ``MAX_PER_DAY`` stories for each day, never two of a day on the same company or
    topic.

    Args:
        headlines: With ``symbols``, from ``STORY_LENGTH`` before ``start`` on, so that a story
            that began before it is recognized as old.
        weights: Assets held, with the part of the money in each, from 0 to 1.
        since: Day from which each asset is held.
        topics: What matters to the person besides the assets.
    """
    by_day: dict[date, list[Story]] = defaultdict(list)
    for story in _stories(headlines, weights, topics):
        if story.day >= start and _matters(story, weights, since):
            by_day[story.day].append(story)
    chosen = []
    for stories in by_day.values():
        subjects = set()
        for story in sorted(
            stories, key=lambda s: (-len(s.publishers), -s.weight, s.published_at, s.rows[0]["id"])
        ):
            subject = story.symbol[:4] if story.symbol else story.topic
            if subject not in subjects and len(subjects) < MAX_PER_DAY:
                subjects.add(subject)
                chosen.append(story)
    return chosen


def _stories(
    headlines: Iterable[dict], weights: Mapping[str, float], topics: Collection[Topic]
) -> Sequence[Story]:
    stories: list[Story] = []
    for row in sorted(headlines, key=lambda row: (row["published_at"], row["id"])):
        title, symbols = row["title"], row["symbols"]
        topic = _topic(row, topics)
        held = symbols & weights.keys()
        if not held and topic is None:
            continue
        companies = {symbol[:4] for symbol in symbols}
        if _is_opinion(row) or len(companies) > _MAX_COMPANIES:
            continue
        published_at, words = datetime.fromisoformat(row["published_at"]), _words(title)
        story = next(
            (
                s
                for s in stories
                if published_at - s.published_at <= STORY_LENGTH
                and (s.symbols & held if held else s.topic is topic and not s.symbols)
                and _alike(s.words, words)
            ),
            None,
        )
        if story is None:
            story = Story([], published_at, set(held), None if held else topic, words)
            stories.append(story)
        story.rows.append(row)
        # Agenda com várias empresas não é o anúncio de uma delas.
        if row.get("topic") == NewsTopic.PAYOUTS and len(companies) == 1:
            story.is_payout = True
        story.publishers.add(_PUBLISHER.get(row["source"], row["source"]))
    return stories


def _is_opinion(row: dict) -> bool:
    """Whether it is, or may be, somebody's opinion.

    The rules look at the title again: what they do not recognize was kept only by the AI
    model, which may take an opinion for a fact.
    """
    topic, title = row.get("topic"), row["title"]
    if topic == NewsTopic.ANALYSTS or _ADVICE.search(title):
        return True
    return topic is not None and topic_rules().topic_of(title, bool(row["symbols"])) in (
        None,
        NewsTopic.ANALYSTS,
    )


def _matters(story: Story, weights: Mapping[str, float], since: Mapping[str, date]) -> bool:
    if story.symbols:
        held = [symbol for symbol in story.symbols if since[symbol] <= story.day]
        if not held:
            return False
        story.symbol = max(held, key=lambda symbol: (weights[symbol], symbol))
        story.weight = weights[story.symbol]
        if story.weight >= _HEAVY or story.is_payout:
            return True
    return len(story.publishers) > 1


def _words(title: str) -> frozenset[str]:
    plain = unicodedata.normalize("NFKD", title.casefold())
    plain = "".join(char for char in plain if not unicodedata.combining(char))
    return frozenset(_WORD.findall(plain)) - _COMMON_WORDS


def _alike(one: frozenset[str], other: frozenset[str]) -> bool:
    """Whether half of the words of the shorter title, and at least two, are in the other."""
    common = len(one & other)
    return common >= 2 and common >= _SAME_WORDS * min(len(one), len(other))
