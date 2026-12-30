"""Sector, ISIN and issuer CNPJ of the B3 assets."""

import logging
import time

from app.market_data.ports import AssetRegistryProvider
from app.repositories.assets_repository import AssetsRepository

logger = logging.getLogger(__name__)


def refresh_registry(
    provider: AssetRegistryProvider,
    assets_repo: AssetsRepository,
    assets: list[dict],
    pause: float = 0.25,
) -> list[str]:
    """Update the registry data of ``assets``; return the symbols that failed."""
    failed = []
    for asset in assets:
        try:
            profile = provider.fetch_profile(asset["symbol"], asset["asset_class"])
            assets_repo.save_profile(asset["id"], profile)
        except Exception:
            logger.exception("Cadastro de %s falhou.", asset["symbol"])
            failed.append(asset["symbol"])
        time.sleep(pause)
    logger.info("Cadastro da B3: %s ativos, %s com falha.", len(assets), len(failed))
    return failed
