"""Daily B3 ingestion: asset prices and benchmarks.

There is no separate backfill: an asset without stored prices, or whose prices
were readjusted by a split or payout, has its whole history (re)loaded.
"""

import logging
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from app.market_data.calendar import HISTORY_START, closed_sessions
from app.market_data.models import Benchmark, Market
from app.market_data.ports import BenchmarkProvider, DailyBarsProvider
from app.market_data.quality import keep_valid, suspect_jumps, was_readjusted
from app.market_data.splits import find_split
from app.repositories.assets_repository import AssetsRepository
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.repositories.daily_bars_repository import DailyBarsRepository

logger = logging.getLogger(__name__)

_WINDOW = timedelta(days=30)
# Critério de aceite da fase 1: 95% dos ativos com o preço do último pregão.
_MAX_FAILURE_RATE = 0.05


@dataclass
class BarsReport:
    """Outcome of one price ingestion.

    ``assets``, ``failed`` and ``stale`` cover the forecast universe. The others, followed
    only because someone holds them, may trade once a week: missing them is expected and
    goes to ``others_missing``. ``splits`` holds ``asset_id``, ``ex_date`` and ``ratio``, as
    text: the history of runs keeps it for the simulated portfolios.
    """

    assets: int = 0
    rows: int = 0
    failed: list[str] = field(default_factory=list)
    stale: list[str] = field(default_factory=list)
    others_missing: list[str] = field(default_factory=list)
    reloaded: list[str] = field(default_factory=list)
    suspect: list[str] = field(default_factory=list)
    splits: list[dict] = field(default_factory=list)

    @property
    def is_acceptable(self) -> bool:
        missing = len(self.failed) + len(self.stale)
        return self.assets > 0 and missing <= _MAX_FAILURE_RATE * self.assets


def ingest_bars(
    provider: DailyBarsProvider,
    assets_repo: AssetsRepository,
    bars_repo: DailyBarsRepository,
    now: datetime,
    pause: float = 0.15,
) -> BarsReport:
    """Bring every active asset up to the last closed session.

    One failing asset never stops the others.
    """
    sessions = closed_sessions(now)
    known_sessions, last_session = set(sessions), sessions[-1]
    window_start = last_session - _WINDOW
    stored = bars_repo.closes_since(window_start)
    report = BarsReport()
    for asset in assets_repo.list_active(Market.B3):
        symbol, recent = asset["symbol"], stored.get(asset["id"], {})
        in_universe = asset.get("forecast_enabled", True)
        report.assets += in_universe
        try:
            bars, split = [], None
            if recent:
                bars = keep_valid(provider.fetch_bars(symbol, window_start), known_sessions)
                split = find_split(recent, bars)
            if not recent or was_readjusted(recent, bars):
                bars = keep_valid(provider.fetch_bars(symbol, HISTORY_START), known_sessions)
                report.reloaded.append(symbol)
            report.rows += bars_repo.upsert(asset["id"], bars, provider.source)
            if split:
                report.splits.append(
                    {
                        "asset_id": asset["id"],
                        "ex_date": split.ex_date.isoformat(),
                        "ratio": str(split.ratio),
                    }
                )
        except Exception as error:
            logger.exception("Preços de %s falharam.", symbol)
            missing = report.failed if in_universe else report.others_missing
            missing.append(f"{symbol}: {type(error).__name__}")
        else:
            if not bars or bars[-1].trade_date < last_session:
                (report.stale if in_universe else report.others_missing).append(symbol)
            report.suspect += [
                f"{symbol} {day}: {change:+.0%}" for day, change in suspect_jumps(bars)
            ]
        time.sleep(pause)
    logger.info(
        "B3 até %s: %s ativos, %s linhas, %s recarregados, %s com falha, %s sem o último pregão.",
        last_session,
        report.assets,
        report.rows,
        len(report.reloaded),
        len(report.failed),
        len(report.stale),
    )
    return report


def ingest_benchmark(
    code: Benchmark, provider: BenchmarkProvider, repo: BenchmarksRepository, now: datetime
) -> int:
    """Append the values published since the last stored one."""
    start: date = repo.last_date(code) or HISTORY_START
    points = provider.fetch_values(start)
    if code is Benchmark.IBOV:  # o Yahoo publica o pregão em andamento e feriados falsos
        sessions = set(closed_sessions(now))
        points = [point for point in points if point.date in sessions]
    rows = repo.upsert(code, points, provider.source)
    logger.info("%s: %s valores gravados.", code, rows)
    return rows
