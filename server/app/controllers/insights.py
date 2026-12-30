"""Model-generated insights for the home page (daily reading)."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.controllers.deps import (
    AssetSummariesRepoDep,
    BenchmarksRepoDep,
    FeaturesRepoDep,
    TickersRepoDep,
    get_claims,
)
from app.market_data.models import Market
from app.schemas.insights import DailyReadingOut
from app.services.insights_service import (
    B3InsightsService,
    InsightsService,
    InsightsUnavailableError,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/insights",
    tags=["insights"],
    dependencies=[Depends(get_claims)],
)


@router.get("/daily-reading", responses={503: {"description": "Leitura indisponível."}})
def get_daily_reading(
    tickers_repo: TickersRepoDep,
    features_repo: FeaturesRepoDep,
    summaries: AssetSummariesRepoDep,
    benchmarks: BenchmarksRepoDep,
    market: Annotated[Market, Query(description="`crypto` por compatibilidade")] = Market.CRYPTO,
) -> DailyReadingOut:
    """Leitura do dia gerada pelo modelo de linguagem (cache global por mercado e dia).

    O texto resume apenas números calculados no servidor — nunca dados
    inventados. Em cripto o dia é o UTC; na B3 é o último pregão fechado, e o
    texto não traz causas. A primeira requisição autenticada do dia gera e
    grava; as demais leem o cache. Sem cache e sem
    geração possível, responde 503 e o front mostra o estado vazio.
    """
    if market is Market.B3:
        service = B3InsightsService(summaries, benchmarks)
    else:
        service = InsightsService(tickers_repo=tickers_repo, features_repo=features_repo)
    try:
        return service.get_daily_reading()
    except InsightsUnavailableError as exc:
        logger.warning("Leitura do dia indisponível: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="A leitura do dia está indisponível no momento.",
        ) from None
