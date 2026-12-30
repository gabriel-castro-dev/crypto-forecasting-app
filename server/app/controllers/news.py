"""Headlines of a market. News of one asset are in the assets routes."""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query

from app.controllers.deps import NewsServiceDep, get_claims
from app.market_data.models import Market
from app.news.topics import NewsTopic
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
    topic: Annotated[
        list[NewsTopic], Query(max_length=7, description="pode repetir; sem ele, todos")
    ] = [],
) -> NewsPageOut:
    """Manchetes do mercado, da mais nova para a mais antiga, sem documentos oficiais.

    `topic` só existe na B3. `updated_at` é a hora da última coleta.
    """
    return news.headlines(market, limit, read_cursor(before) if before else None, topic)
