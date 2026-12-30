"""Daily ingestion of B3 payouts, announced and paid."""

import logging
import time
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import date

from app.market_data.calendar import next_session
from app.market_data.models import CorporateEvent, Market, NoticeBatch
from app.market_data.payouts import AssetLinker, merge
from app.market_data.ports import AssetRegistryProvider, PayoutNoticesProvider
from app.repositories.assets_repository import AssetsRepository
from app.repositories.corporate_events_repository import CorporateEventsRepository

logger = logging.getLogger(__name__)

_MAX_FAILURE_RATE = 0.1
# Em dia de poucos avisos, um ou dois já passariam da taxa. A próxima rodada tenta de novo.
_TOLERATED_FAILURES = 2


@dataclass
class EventsReport:
    """Outcome of one payout ingestion.

    Attributes:
        notices: Notices read, by source.
        failed: What could not be read, by source.
        problems: Sources whose failures passed the limit.
    """

    assets: int = 0
    written: int = 0
    deleted: int = 0
    notices: dict[str, int] = field(default_factory=dict)
    failed: dict[str, list[str]] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)

    def add_source(self, source: str, read: int, failed: list[str]) -> None:
        self.failed[source] = failed
        if len(failed) > max(_TOLERATED_FAILURES, _MAX_FAILURE_RATE * (read + len(failed))):
            self.problems.append(f"{source}: {len(failed)} falhas")


def ingest_events(
    registry: AssetRegistryProvider,
    notice_providers: Sequence[PayoutNoticesProvider],
    assets_repo: AssetsRepository,
    events_repo: CorporateEventsRepository,
    since: date,
    today: date,
    pause: float = 0.25,
) -> EventsReport:
    """Bring the payouts of every active asset up to date.

    One failing source or asset never stops the others: what is already stored for it
    stays as it was.
    """
    report = EventsReport()
    stored = events_repo.by_asset()
    assets = assets_repo.list_active(Market.B3)
    linker = AssetLinker(assets)

    announced: dict[int, list[CorporateEvent]] = defaultdict(list)
    reread: set[tuple[str, str]] = set()
    for provider in notice_providers:
        batch = _fetch_notices(provider, since, report)
        reread |= {(provider.source, ref) for ref in batch.withdrawn}
        for notice in batch.notices:
            reread.add((provider.source, notice.ref))
            for event in notice.events:
                announced[linker.find(event)].append(event)

    wanted: dict[int, list[CorporateEvent]] = {}
    unanswered = []
    for asset in assets:
        report.assets += 1
        previous = list(stored.get(asset["id"], {}).values())
        try:
            listed = registry.fetch_events(asset["symbol"])
            official = [event for event in listed if linker.find(event) == asset["id"]]
        except Exception:
            logger.exception("Proventos de %s falharam.", asset["symbol"])
            unanswered.append(asset["symbol"])
            official = None
        still_valid = [
            event
            for event in previous
            if event.source != registry.source and (event.source, event.source_ref) not in reread
        ]
        merged = merge(
            official,
            still_valid + announced[asset["id"]],
            [event for event in previous if event.source == registry.source],
            today,
        )
        wanted[asset["id"]] = [
            replace(event, ex_date=next_session(event.record_date)) for event in merged
        ]
        time.sleep(pause)
    report.add_source(registry.source, report.assets - len(unanswered), unanswered)
    report.written, report.deleted = events_repo.replace(stored, wanted)
    logger.info(
        "Proventos da B3: %s ativos, avisos lidos %s, %s linhas gravadas, %s removidas, falhas %s.",
        report.assets,
        report.notices,
        report.written,
        report.deleted,
        {source: len(failed) for source, failed in report.failed.items()},
    )
    return report


def _fetch_notices(
    provider: PayoutNoticesProvider, since: date, report: EventsReport
) -> NoticeBatch:
    try:
        batch = provider.fetch_notices(since)
    except Exception as error:
        logger.exception("Avisos de %s falharam.", provider.source)
        report.problems.append(f"{provider.source}: {type(error).__name__}")
        return NoticeBatch()
    report.notices[provider.source] = len(batch.notices)
    report.add_source(provider.source, len(batch.notices), batch.failed)
    return batch
