"""Quarterly choice of the B3 assets that receive forecasts."""

import logging
import statistics
import time
from datetime import date, timedelta

from app.market_data.models import AssetClass, ListedAsset, Market, MarketDataError
from app.market_data.ports import AssetCatalogProvider, DailyBarsProvider
from app.repositories.assets_repository import AssetsRepository

logger = logging.getLogger(__name__)

UNIVERSE_SIZE = 150
MIN_FIIS = 30
_LOOKBACK = timedelta(days=90)
_MIN_TRADED_SESSIONS = 40
_MAX_FAILURE_RATE = 0.1


def refresh_universe(
    catalog: AssetCatalogProvider,
    bars: DailyBarsProvider,
    assets_repo: AssetsRepository,
    today: date,
    pause: float = 0.15,
) -> dict:
    """Rank every listed asset by the median money traded over ~3 months; store the choice.

    The listing itself says nothing about liquidity: its order follows the volume of
    the current day, which means little while the session is open.

    Raises:
        MarketDataError: When too many assets could not be measured or too few
            qualify; the current universe is then left untouched.
    """
    listed = {asset.symbol: asset for asset in catalog.list_assets()}

    typical_value: dict[str, float] = {}
    failed = []
    for symbol in listed:
        try:
            history = bars.fetch_bars(symbol, today - _LOOKBACK)
        except MarketDataError as error:
            logger.warning("%s fora do ranking: %s", symbol, error)
            failed.append(symbol)
        else:
            traded = [bar.close * bar.volume for bar in history if bar.volume]
            if len(traded) >= _MIN_TRADED_SESSIONS:
                typical_value[symbol] = statistics.median(traded)
        time.sleep(pause)

    if len(failed) > _MAX_FAILURE_RATE * len(listed):
        raise MarketDataError(f"{len(failed)} de {len(listed)} ativos sem resposta")
    ranked = sorted(typical_value, key=typical_value.__getitem__, reverse=True)
    universe = select_universe([listed[symbol] for symbol in ranked])
    if len(universe) < UNIVERSE_SIZE:
        raise MarketDataError(f"Só {len(universe)} ativos qualificados")

    assets_repo.register_listed(Market.B3, listed.values())
    left = assets_repo.replace_forecast_universe(Market.B3, universe)
    by_class = {
        kind.value: sum(asset.asset_class is kind for asset in universe)
        for kind in AssetClass
        if kind is not AssetClass.CRYPTO
    }
    logger.info("Universo da B3: %s; saíram: %s", by_class, ", ".join(left) or "nenhum")
    return {"universe": by_class, "left": left, "failed": failed}


def select_universe(
    ranked: list[ListedAsset], size: int = UNIVERSE_SIZE, min_fiis: int = MIN_FIIS
) -> list[ListedAsset]:
    """Take the most traded assets, reserving room for at least ``min_fiis`` FIIs."""
    fiis = [asset for asset in ranked if asset.asset_class is AssetClass.FII][:min_fiis]
    reserved = {asset.symbol for asset in fiis}
    others = [asset for asset in ranked if asset.symbol not in reserved]
    return fiis + others[: size - len(fiis)]
