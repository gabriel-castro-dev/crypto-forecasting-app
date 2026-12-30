"""Headlines of a market. News of one asset are in the assets routes."""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query

from app.controllers.deps import NewsServiceDep, get_claims
from app.market_data.models import Market
from app.schemas.news import NewsPageOut
from app.services.news_service import read_cursor

router = APIRouter(
    prefix="/api/v1/news",
    tags=["news"],
    dependencies=[Depends(get_claims)],
    responses={503: {"description": "Notícias ainda não disponíveis."}},
)

NewsCursor = Annotated[
    Optional[str],
    Query(pattern=r"^\d{1,10}-\d{1,18}$", description="`next_before` da página anterior"),
]
NewsLimit = Annotated[int, Query(ge=1, le=50)]


@router.get("")
def list_headlines(
    news: NewsServiceDep,
    market: Market = Market.B3,
    limit: NewsLimit = 20,
    before: NewsCursor = None,
) -> NewsPageOut:
    """Manchetes do mercado, da mais nova para a mais antiga, sem documentos oficiais."""
    return news.headlines(market, limit, read_cursor(before) if before else None)
