"""Read endpoints for assets of any market."""

from datetime import date
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.controllers.deps import AssetCatalogDep, PayoutsServiceDep, get_claims
from app.market_data.models import AssetClass, Market
from app.schemas.assets import AssetDetailOut, AssetEventsOut, AssetOut, DailyBarOut
from app.services.payouts_service import paid_last_12_months

router = APIRouter(
    prefix="/api/v1/assets",
    tags=["assets"],
    dependencies=[Depends(get_claims)],
)

_Symbol = Annotated[str, Path(pattern=r"^[A-Za-z0-9]{1,20}$", description="ex.: PETR4")]
# Sem aspas nem barra invertida: o texto entra num filtro do PostgREST.
_SearchText = Annotated[
    Optional[str],
    Query(max_length=40, pattern=r'^[^"\\%*]*$', description="parte do código ou do nome"),
]


@router.get("")
def list_assets(
    catalog: AssetCatalogDep,
    market: Market = Market.B3,
    asset_class: Annotated[Optional[AssetClass], Query(alias="class")] = None,
    q: _SearchText = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 200,
) -> list[AssetOut]:
    """Ativos de um mercado, em ordem alfabética de código."""
    rows = catalog.search(market, asset_class, (q or "").strip() or None, limit)
    return [AssetOut.model_validate(row) for row in rows]


@router.get("/{market}/{symbol}")
def get_asset(market: Market, symbol: _Symbol, catalog: AssetCatalogDep) -> AssetDetailOut:
    """Cadastro do ativo com o pregão mais recente."""
    asset = _find_or_404(catalog, market, symbol)
    latest = catalog.bars(asset, limit=1)
    return AssetDetailOut.model_validate({**asset, "last_bar": latest[0] if latest else None})


@router.get("/{market}/{symbol}/bars")
def list_bars(
    market: Market,
    symbol: _Symbol,
    catalog: AssetCatalogDep,
    limit: Annotated[int, Query(ge=1, le=1000)] = 252,
    start: Annotated[Optional[date], Query(description="AAAA-MM-DD, inclusivo")] = None,
    end: Annotated[Optional[date], Query(description="AAAA-MM-DD, inclusivo")] = None,
) -> list[DailyBarOut]:
    """Barras diárias, da mais recente para a mais antiga."""
    asset = _find_or_404(catalog, market, symbol)
    return [DailyBarOut.model_validate(row) for row in catalog.bars(asset, limit, start, end)]


@router.get(
    "/{market}/{symbol}/events",
    responses={503: {"description": "Proventos ainda não disponíveis."}},
)
def list_events(
    market: Market,
    symbol: _Symbol,
    catalog: AssetCatalogDep,
    payouts: PayoutsServiceDep,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> AssetEventsOut:
    """Proventos anunciados e pagos, da data-com mais recente para a mais antiga.

    `paid_12m` soma tudo o que foi pago em 12 meses, sem depender de `limit`. Cripto não
    tem proventos: responde a lista vazia.
    """
    asset = _find_or_404(catalog, market, symbol)
    events = payouts.list_for([asset["id"]])[asset["id"]] if market is Market.B3 else []
    return AssetEventsOut.model_validate(
        {"paid_12m": paid_last_12_months(events), "events": events[:limit]}
    )


def _find_or_404(catalog: AssetCatalogDep, market: Market, symbol: str) -> dict:
    asset = catalog.find(market, symbol.upper())
    if asset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return asset
