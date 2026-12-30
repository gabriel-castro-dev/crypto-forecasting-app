"""Collection of news and filings from every source."""

import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from app.market_data.calendar import next_session
from app.news.matching import AssetMatcher
from app.news.models import FilingType, LinkedItem, NewsItem, NewsKind
from app.news.ports import NewsProvider
from app.news.rescue import HeadlineRescue, RescueReport
from app.repositories.news_repository import NewsRepository, SourceState

logger = logging.getLogger(__name__)

RETENTION = timedelta(days=90)
_BRASILIA = timezone(timedelta(hours=-3))
_USUAL_PERIOD = timedelta(hours=48)
# Primeira coleta de uma fonte, ou depois de muito tempo fora do ar.
_MAX_PERIOD = timedelta(days=30)
_OVERLAP = timedelta(hours=1)
_CLOCK_TOLERANCE = timedelta(hours=1)
_MAX_FAILURES = 3
_EXCHANGE, _REGULATOR = "b3", "cvm"


@dataclass
class NewsReport:
    """Outcome of one collection.

    Attributes:
        read: Items each source answered.
        kept: Items about a followed asset or about the market, by source.
        failed: Why each failed source failed.
        problems: What makes the run fail: every source down, or one down for 3 runs.
        rescue: What the AI model brought back from what the rules would lose.
    """

    added: int = 0
    read: dict[str, int] = field(default_factory=dict)
    kept: dict[str, int] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)
    rescue: RescueReport = field(default_factory=RescueReport)


def collect_news(
    providers: Sequence[NewsProvider],
    matcher: AssetMatcher,
    repo: NewsRepository,
    now: datetime,
    rescue: HeadlineRescue | None = None,
) -> NewsReport:
    """Read every source, store what matters and apply the retention.

    One failing source never stops the others. Running again adds only what was published
    in between.

    Args:
        rescue: Without it, only the rules choose the headlines.
    """
    rescue = rescue or HeadlineRescue()
    report = NewsReport(rescue=rescue.report)
    states = repo.source_states()
    for provider in providers:
        source = provider.source
        state = states.get(source, SourceState())
        try:
            items = provider.fetch(_since(state, now))
        except Exception as error:
            logger.exception("Notícias de %s falharam.", source)
            state = SourceState(state.last_success_at, state.consecutive_failures + 1)
            repo.save_source(source, state)
            report.failed[source] = f"{type(error).__name__}: {error}"
            if state.consecutive_failures >= _MAX_FAILURES:
                report.problems.append(f"{source}: {state.consecutive_failures} falhas seguidas")
            continue
        linked, left_out = [], []
        for item in _usable(items, now):
            if link := matcher.link(item):
                linked.append(link)
            elif item.kind is NewsKind.NEWS and _is_new(item, state):
                left_out.append(item)
        linked += rescue.rescue(left_out)
        if source == _REGULATOR:
            linked = _missing_from_exchange(linked, repo)
        report.read[source], report.kept[source] = len(items), len(linked)
        report.added += repo.save(linked)
        repo.save_source(source, SourceState(last_success_at=now))
    if providers and not report.read:
        report.problems = ["nenhuma fonte respondeu"]
    repo.delete_before(now - RETENTION)
    logger.info(
        "Notícias: %s novas; lidas %s; guardadas %s; fontes com falha: %s.",
        report.added,
        report.read,
        report.kept,
        ", ".join(report.failed) or "nenhuma",
    )
    looked = report.rescue
    logger.info(
        "Conferência por IA (%s, pedido %s): %s conferidas, %s resgatadas, %s sem conferência; "
        "%s chamadas, %s tokens de entrada e %s de saída.",
        looked.model or "desligada",
        looked.prompt,
        looked.checked,
        looked.rescued,
        looked.unchecked,
        looked.calls,
        looked.input_tokens,
        looked.output_tokens,
    )
    return report


def _is_new(item: NewsItem, state: SourceState) -> bool:
    """Whether no earlier run saw it. What is left out is not stored, and every run reads the
    last 48 hours again: without this, the model would be paid for the same headline many times.
    """
    return state.last_success_at is None or item.published_at >= state.last_success_at - _OVERLAP


def _since(state: SourceState, now: datetime) -> datetime:
    oldest = now - _MAX_PERIOD
    if state.last_success_at is None:
        return oldest
    return max(min(now - _USUAL_PERIOD, state.last_success_at - _OVERLAP), oldest)


def _usable(items: list[NewsItem], now: datetime) -> list[NewsItem]:
    """Items without future dates and, among headlines, without repeated titles.

    An outlet sometimes republishes a story at another address; the first one stays.
    """
    usable, titles = [], set()
    for item in sorted(items, key=lambda item: item.published_at):
        repeated = item.kind is NewsKind.NEWS and item.title.casefold() in titles
        if repeated or item.published_at > now + _CLOCK_TOLERANCE:
            continue
        titles.add(item.title.casefold())
        usable.append(item)
    return usable


def _missing_from_exchange(linked: list[LinkedItem], repo: NewsRepository) -> list[LinkedItem]:
    """CVM filings that B3 did not publish.

    Both publish the same document under different titles and links. They are the same when
    company and type match and B3 published it on the day of the delivery or on the next
    session. Each B3 filing answers for one from the CVM.
    """
    if not linked:
        return []
    first = min(each.item.published_at for each in linked)
    published: list[tuple[datetime, FilingType, set[str]]] = [
        (datetime.fromisoformat(row["published_at"]), row["filing_type"], row["symbols"])
        for row in repo.filings_since(_EXCHANGE, first)
    ]
    missing = []
    for each in linked:
        delivered = each.item.published_at.astimezone(_BRASILIA).date()
        last_day = next_session(delivered) or delivered
        symbols = {key.symbol for key in each.assets}
        same = next(
            (
                filing
                for filing in published
                if filing[1] == each.item.filing_type
                and filing[2] & symbols
                and delivered <= filing[0].astimezone(_BRASILIA).date() <= last_day
            ),
            None,
        )
        if same:
            published.remove(same)
        else:
            missing.append(each)
    return missing
