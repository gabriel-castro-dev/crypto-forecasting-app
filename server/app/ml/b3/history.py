"""Price history used by the B3 models, in one table whatever the source.

Columns of ``bars``: ``symbol, asset_class, trade_date, open, high, low, close,
adj_close, volume``. Jobs read it from the database (``jobs.py``); research reads
it from Yahoo with a local cache, so no experiment touches production.
"""

import logging
import time
from collections.abc import Collection
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

from app.ingestion.b3_universe import refresh_universe
from app.market_data.calendar import HISTORY_START, closed_sessions
from app.market_data.http import build_http_client
from app.market_data.models import ListedAsset, Market
from app.market_data.providers.brapi import BrapiCatalog
from app.market_data.providers.yahoo import YahooDailyBars, YahooIbovespa
from app.market_data.quality import keep_valid

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class History:
    bars: pd.DataFrame
    ibov: pd.Series  # fechamento por pregão, índice DatetimeIndex


class _ChosenUniverse:
    """Stands in for ``AssetsRepository``: keeps the choice instead of storing it."""

    def __init__(self) -> None:
        self.assets: list[ListedAsset] = []

    def register_listed(self, market: Market, listed: Collection[ListedAsset]) -> None:
        """Nothing to register: research only needs the choice."""

    def replace_forecast_universe(self, market: Market, universe: list[ListedAsset]) -> list[str]:
        self.assets = universe
        return []


def load_research_history(cache: Path) -> History:
    """Read the cached history, downloading it from Yahoo on the first use."""
    bars_file, ibov_file = cache / "bars.csv", cache / "ibov.csv"
    if not (bars_file.exists() and ibov_file.exists()):
        cache.mkdir(parents=True, exist_ok=True)
        _download(bars_file, ibov_file)
    bars = pd.read_csv(bars_file, parse_dates=["trade_date"])
    ibov = pd.read_csv(ibov_file, parse_dates=["date"], index_col="date")["value"]
    return History(bars, ibov)


def _download(bars_file: Path, ibov_file: Path, pause: float = 0.3) -> None:
    now = datetime.now(timezone.utc)
    sessions = set(closed_sessions(now))
    chosen = _ChosenUniverse()
    with build_http_client() as client:
        yahoo = YahooDailyBars(client)
        refresh_universe(BrapiCatalog(client), yahoo, chosen, _today(now), pause)
        rows = []
        for asset in chosen.assets:
            for bar in keep_valid(yahoo.fetch_bars(asset.symbol, HISTORY_START), sessions):
                rows.append(
                    {"symbol": asset.symbol, "asset_class": asset.asset_class, **asdict(bar)}
                )
            time.sleep(pause)
        points = YahooIbovespa(client).fetch_values(HISTORY_START)
    ibov = pd.Series({p.date: p.value for p in points if p.date in sessions}, name="value")
    ibov.rename_axis("date").to_csv(ibov_file)
    pd.DataFrame(rows).to_csv(bars_file, index=False)
    logger.info("Histórico em cache: %s ativos, %s barras.", len(chosen.assets), len(rows))


def _today(now: datetime) -> date:
    return now.date()
