"""Read endpoints for assets of any market."""

from datetime import date
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.controllers.deps import (
    AssetCatalogDep,
    AssetForecastsDep,
    AssetIndicatorsDep,
    AssetSummariesRepoDep,
    NewsServiceDep,
    PayoutsServiceDep,
    SplitsRepoDep,
    get_claims,
)
from app.controllers.news import NewsCursor, NewsLimit
from app.market_data.models import AssetClass, Market
from app.schemas.asset_forecast import AssetForecastOut, SignalOut
from app.schemas.assets import (
    AssetDetailOut,
    AssetEventOut,
    AssetEventsOut,
    AssetIndicatorsOut,
    AssetListItemOut,
    AssetListOut,
    AssetOut,
    DailyBarOut,
)
from app.schemas.news import MoveOut, NewsPageOut
from app.services.asset_indicators import (
    SESSIONS_PER_YEAR,
    change_pct,
    volatility_level,
    volatility_pct,
)
from app.services.asset_lists import AssetList, rank
from app.services.news_service import read_cursor
from app.services.payouts_service import paid_last_12_months

router = APIRouter(
    prefix="/api/v1/assets",
    tags=["assets"],
    dependencies=[Depends(get_claims)],
)

_NOT_READY = {503: {"description": "Dados ainda não disponíveis."}}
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


@router.get(
    "/{market}/{symbol}/events",
    responses=_NOT_READY,
)
def list_events(
    market: Market,
    symbol: _Symbol,
    catalog: AssetCatalogDep,
    payouts: PayoutsServiceDep,
    splits: SplitsRepoDep,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> AssetEventsOut:
    """Proventos anunciados e pagos, da data-com mais recente para a mais antiga.

    O resumo de 12 meses não depende de `limit`. Cripto não tem proventos: a lista vem vazia.
    """
    asset = _find_or_404(catalog, market, symbol)
    if market is not Market.B3:
        return AssetEventsOut(gross_per_unit_12m=0, events=[])
    events = payouts.list_for([asset])[asset["id"]]
    latest = catalog.bars(asset, limit=1)
    price_date = date.fromisoformat(str(latest[0]["trade_date"])) if latest else None
    asset_splits = splits.list_for([asset["id"]]).get(asset["id"], [])
    paid = float(paid_last_12_months(events, asset_splits, price_date))
    return AssetEventsOut(
        gross_per_unit_12m=paid,
        yield_12m_pct=round(100 * paid / latest[0]["close"], 2) if latest else None,
        events=[AssetEventOut.model_validate(event) for event in events[:limit]],
    )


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


@router.get("/{market}/{symbol}/forecast", responses=_NOT_READY)
def get_forecast(
    market: Market, symbol: _Symbol, catalog: AssetCatalogDep, forecasts: AssetForecastsDep
) -> list[AssetForecastOut]:
    """Faixa provável, risco e força relativa: um item por horizonte (5, 21 e 63 pregões).

    `is_fallback=true` indica faixa **histórica**: nenhum modelo passou no gate.
    404 quando o ativo não existe ou ainda não tem previsão (inclusive cripto,
    que continua em `/forecasts`).
    """
    asset = _find_or_404(catalog, market, symbol)
    found = forecasts.latest([asset["id"]]) if market is Market.B3 else {}
    if not found:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Forecast not available")
    return found[asset["id"]]


@router.get("/{market}/{symbol}/signals", responses=_NOT_READY)
def list_signals(
    market: Market, symbol: _Symbol, catalog: AssetCatalogDep, forecasts: AssetForecastsDep
) -> list[SignalOut]:
    """Fatos observáveis sobre o ativo, com os números do motivo, data e horizonte.

    Nunca diz o que fazer. `[]` quando nada se destaca.
    """
    asset = _find_or_404(catalog, market, symbol)
    if market is not Market.B3:
        return []
    return forecasts.signals([asset["id"]]).get(asset["id"], [])


@router.get("/{market}/{symbol}/news", responses=_NOT_READY)
def list_news(
    market: Market,
    symbol: _Symbol,
    catalog: AssetCatalogDep,
    news: NewsServiceDep,
    limit: NewsLimit = 10,
    before: NewsCursor = None,
) -> NewsPageOut:
    """Manchetes e documentos oficiais ligados ao ativo, do mais novo ao mais antigo.

    Só título, link, data e fonte, por 90 dias.
    """
    asset = _find_or_404(catalog, market, symbol)
    return news.for_asset(asset, limit, read_cursor(before) if before else None)


@router.get("/{market}/{symbol}/moves", responses=_NOT_READY)
def list_moves(
    market: Market,
    symbol: _Symbol,
    catalog: AssetCatalogDep,
    news: NewsServiceDep,
    limit: Annotated[int, Query(ge=1, le=20)] = 1,
) -> list[MoveOut]:
    """Variações fortes dos últimos 90 dias, da mais nova para a mais antiga.

    Forte: o retorno menos o do Ibovespa (em cripto, o do Bitcoin) passa de 2 desvios-padrão
    das 60 sessões anteriores e de 1 ponto percentual. `items` traz o que saiu entre os dois
    fechamentos. Isso mostra proximidade no tempo, não causa.
    """
    return news.moves(_find_or_404(catalog, market, symbol), limit)


def _find_or_404(catalog: AssetCatalogDep, market: Market, symbol: str) -> dict:
    asset = catalog.find(market, symbol.upper())
    if asset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return asset
