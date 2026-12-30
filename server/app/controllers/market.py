"""The B3 market as a whole: last session and announced payouts."""

from datetime import datetime, timedelta, timezone
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.controllers.deps import (
    MarketSessionServiceDep,
    PayoutsServiceDep,
    PortfolioServiceDep,
    get_claims,
)
from app.schemas.market_session import MarketIndexesOut, MarketPayoutsOut, MarketSessionOut
from app.services.market_payouts import Owner, list_payouts, page

router = APIRouter(
    prefix="/api/v1/market",
    tags=["market"],
    dependencies=[Depends(get_claims)],
    responses={
        404: {"description": "Carteira não encontrada."},
        503: {"description": "Dados ainda não disponíveis."},
    },
)

_BRASILIA = timezone(timedelta(hours=-3))
_Portfolio = Annotated[
    Optional[UUID], Query(description="marca o que é da pessoa; sem ela, só o mercado")
]


@router.get("/session")
def get_session(
    service: MarketSessionServiceDep, portfolio_id: _Portfolio = None
) -> MarketSessionOut:
    """Resumo do último pregão fechado: índice, dólar, altas, baixas e a carteira da pessoa.

    `status` diz se os números são desse pregão ou se, por enquanto, só há manchetes: os
    preços chegam na manhã seguinte. Diz também se hoje tem pregão e quando a bolsa abre.
    """
    return service.last(portfolio_id and str(portfolio_id))


@router.get("/indexes")
def get_indexes(service: MarketSessionServiceDep) -> MarketIndexesOut:
    """Ibovespa e dólar do último pregão com preço, para a linha do Início."""
    found = service.indexes()
    if found is None:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, detail="Ainda não há dados do pregão."
        )
    return found


@router.get("/payouts")
def list_market_payouts(
    payouts: PayoutsServiceDep,
    portfolios: PortfolioServiceDep,
    portfolio_id: _Portfolio = None,
    owner: Annotated[
        Owner, Query(description="`mine` e `others` dependem de `portfolio_id`")
    ] = Owner.ALL,
    days: Annotated[
        Optional[int], Query(ge=1, le=365, description="só os anunciados nos últimos dias")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=10_000)] = 0,
) -> MarketPayoutsOut:
    """Proventos a pagar de todas as empresas e fundos acompanhados, do anúncio mais novo."""
    held, expected = portfolios.expected_income(str(portfolio_id)) if portfolio_id else (set(), [])
    today = datetime.now(_BRASILIA).date()
    since = today - timedelta(days=days) if days else None
    return page(list_payouts(payouts.upcoming(), held, expected, owner, since), limit, offset)
