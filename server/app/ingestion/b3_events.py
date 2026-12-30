"""Daily ingestion of B3 payouts, announced and paid, and of splits."""

import logging
import time
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import date

from app.market_data.calendar import next_session
from app.market_data.models import AnnouncedSplit, CorporateEvent, Market, NoticeBatch
from app.market_data.payouts import AssetLinker, merge
from app.market_data.ports import AssetRegistryProvider, PayoutNoticesProvider
from app.repositories.assets_repository import AssetsRepository
from app.repositories.corporate_events_repository import CorporateEventsRepository
from app.repositories.splits_repository import SplitsRepository

logger = logging.getLogger(__name__)

_MAX_FAILURE_RATE = 0.1
_SPLITS = "desdobramentos"


@dataclass
class EventsReport:
    """Outcome of one ingestion of payouts and splits.

    Attributes:
        notices: Notices read, by source.
        failed: What could not be read, by source.
        problems: What makes the run fail. Unread notices alone do not: the exchange lists
            the same payouts later, and the source is only a problem when nothing was read.
    """

    assets: int = 0
    written: int = 0
    deleted: int = 0
    splits_written: int = 0
    notices: dict[str, int] = field(default_factory=dict)
    failed: dict[str, list[str]] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


def ingest_events(
    registry: AssetRegistryProvider,
    notice_providers: Sequence[PayoutNoticesProvider],
    assets_repo: AssetsRepository,
    events_repo: CorporateEventsRepository,
    splits_repo: SplitsRepository,
    since: date,
    today: date,
    pause: float = 0.25,
) -> EventsReport:
    """Bring the payouts and splits of every active asset up to date.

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
    splits: dict[int, list[AnnouncedSplit]] = {}
    unanswered, unread_splits = [], []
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
        else:
            try:
                announced_splits = registry.fetch_splits(asset["symbol"])
            except Exception:
                logger.exception("Desdobramentos de %s falharam.", asset["symbol"])
                unread_splits.append(asset["symbol"])
            else:
                # Resposta toda vazia pode ser falha da B3: não apaga o que já se sabe.
                if listed or announced_splits:
                    splits[asset["id"]] = [
                        split for split in announced_splits if linker.find(split) == asset["id"]
                    ]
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
    for part, failed in ((registry.source, unanswered), (_SPLITS, unread_splits)):
        report.failed[part] = failed
        if len(failed) > _MAX_FAILURE_RATE * report.assets:
            report.problems.append(f"{part}: {len(failed)} falhas")
    report.written, report.deleted = events_repo.replace(stored, wanted)
    report.splits_written = splits_repo.replace(splits, registry.source)
    logger.info(
        "Proventos da B3: %s ativos, avisos lidos %s, %s linhas gravadas, %s removidas, "
        "%s desdobramentos gravados, falhas %s.",
        report.assets,
        report.notices,
        report.written,
        report.deleted,
        report.splits_written,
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
    report.failed[provider.source] = batch.failed
    if batch.failed and not batch.notices:
        report.problems.append(f"{provider.source}: nenhum aviso lido")
    return batch
