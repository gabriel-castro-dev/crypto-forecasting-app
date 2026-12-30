"""Read endpoints for assets of any market."""

from datetime import date
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.controllers.deps import (
    AssetCatalogDep,
    AssetIndicatorsDep,
    AssetSummariesRepoDep,
    get_claims,
)
from app.market_data.models import AssetClass, Market
from app.schemas.assets import (
    AssetDetailOut,
    AssetIndicatorsOut,
    AssetListItemOut,
    AssetListOut,
    AssetOut,
    DailyBarOut,
)
from app.services.asset_indicators import (
    SESSIONS_PER_YEAR,
    change_pct,
    volatility_level,
    volatility_pct,
)
from app.services.asset_lists import AssetList, rank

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
    market: Annotated[Optional[Market], Query(description="sem ele, busca nos dois")] = None,
    asset_class: Annotated[Optional[AssetClass], Query(alias="class")] = None,
    q: _SearchText = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 200,
) -> list[AssetOut]:
    """Ativos em ordem alfabética de código.

    Sem `market`, busca nos dois mercados: primeiro os códigos que começam com `q`, e a B3
    antes de cripto.
    """
    rows = catalog.search(market, asset_class, (q or "").strip() or None, limit)
    return [AssetOut.model_validate(row) for row in rows]


@router.get("/lists", responses={503: {"description": "Listas ainda não disponíveis."}})
def list_ranked_assets(
    summaries: AssetSummariesRepoDep,
    market: Market = Market.B3,
    kind: Annotated[AssetList, Query(alias="list")] = AssetList.MOST_TRADED,
    asset_class: Annotated[Optional[AssetClass], Query(alias="class")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AssetListOut:
    """Mais negociados, maiores altas ou maiores baixas do último dia fechado.

    Altas e baixas só trazem ativos que negociaram mais de 1 milhão no dia, na moeda do
    mercado. Em cripto o dia fecha às 00:00 UTC.
    """
    ranked = rank(summaries.list_market(market), kind, asset_class)
    return AssetListOut(
        total=len(ranked),
        items=[
            AssetListItemOut.model_validate(
                {**row, "volatility_level": volatility_level(row["volatility_pct"])}
            )
            for row in ranked[offset : offset + limit]
        ],
    )


@router.get("/{market}/{symbol}")
def get_asset(market: Market, symbol: _Symbol, catalog: AssetCatalogDep) -> AssetDetailOut:
    """Cadastro do ativo com o pregão mais recente, a variação do dia e a oscilação."""
    asset = _find_or_404(catalog, market, symbol)
    bars = catalog.bars(asset, limit=SESSIONS_PER_YEAR[market] + 1)
    return AssetDetailOut.model_validate(
        {
            **asset,
            "last_bar": bars[0] if bars else None,
            "change_pct": change_pct(bars),
            "volatility_level": volatility_level(volatility_pct(bars, market)),
        }
    )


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


@router.get("/{market}/{symbol}/indicators")
def get_indicators(
    market: Market,
    symbol: _Symbol,
    catalog: AssetCatalogDep,
    indicators: AssetIndicatorsDep,
    limit: Annotated[int, Query(ge=1, le=800, description="sessões em `history`")] = 252,
) -> AssetIndicatorsOut:
    """Indicadores do modo avançado, calculados das barras diárias.

    `history` traz as linhas do gráfico, da sessão mais recente para a mais antiga. Um
    indicador sem sessões suficientes vem `null`.
    """
    asset = _find_or_404(catalog, market, symbol)
    return AssetIndicatorsOut.model_validate(indicators.calculate(asset, limit))


def _find_or_404(catalog: AssetCatalogDep, market: Market, symbol: str) -> dict:
    asset = catalog.find(market, symbol.upper())
    if asset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return asset
