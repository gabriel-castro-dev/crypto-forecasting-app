"""Read endpoints for assets of any market."""

from datetime import date
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.controllers.deps import AssetCatalogDep, AssetForecastsDep, get_claims
from app.controllers.missing_table import unavailable_without_table
from app.market_data.models import AssetClass, Market
from app.schemas.asset_forecast import AssetForecastOut, SignalOut
from app.schemas.assets import AssetDetailOut, AssetOut, DailyBarOut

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


@router.get("/{market}/{symbol}/forecast")
def get_forecast(
    market: Market, symbol: _Symbol, catalog: AssetCatalogDep, forecasts: AssetForecastsDep
) -> list[AssetForecastOut]:
    """Faixa provável, risco e força relativa: um item por horizonte (5, 21 e 63 pregões).

    `is_fallback=true` indica faixa **histórica**: nenhum modelo passou no gate.
    404 quando o ativo não existe ou ainda não tem previsão (inclusive cripto,
    que continua em `/forecasts`); 503 enquanto as tabelas não existem no banco.
    """
    asset = _find_or_404(catalog, market, symbol)
    with unavailable_without_table("Forecasts"):
        found = forecasts.latest([asset["id"]]) if market is Market.B3 else {}
    if not found:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Forecast not available")
    return found[asset["id"]]


@router.get("/{market}/{symbol}/signals")
def list_signals(
    market: Market, symbol: _Symbol, catalog: AssetCatalogDep, forecasts: AssetForecastsDep
) -> list[SignalOut]:
    """Fatos observáveis sobre o ativo, com os números do motivo, data e horizonte.

    Nunca diz o que fazer. `[]` quando nada se destaca.
    """
    asset = _find_or_404(catalog, market, symbol)
    if market is not Market.B3:
        return []
    with unavailable_without_table("Signals"):
        return forecasts.signals([asset["id"]]).get(asset["id"], [])


def _find_or_404(catalog: AssetCatalogDep, market: Market, symbol: str) -> dict:
    asset = catalog.find(market, symbol.upper())
    if asset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return asset
