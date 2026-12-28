"""Read endpoint telling how recent each data source is."""

from datetime import datetime, timedelta, timezone
from typing import NamedTuple

from fastapi import APIRouter, Depends
from pydantic import TypeAdapter

from app.controllers.deps import FreshnessRepoDep, get_claims
from app.schemas.freshness import SourceFreshnessOut

router = APIRouter(
    prefix="/api/v1/freshness",
    tags=["freshness"],
    dependencies=[Depends(get_claims)],
)


class _Source(NamedTuple):
    name: str
    table: str
    column: str
    stale_after_hours: int


# Limiares do Design.md §13.1. As fontes 1d usam 50 h porque o registro mais novo
# leva a hora de abertura do dia; previsões levam a hora da rodada diária.
_SOURCES = (
    _Source("klines_1d", "klines_1d", "open_time", 50),
    _Source("features_1d", "features_24h", "timestamp", 50),
    _Source("tickers_24h", "ticker_24hr_history", "close_time", 2),
    _Source("forecasts", "predictions", "run_at", 26),
)

_datetime = TypeAdapter(datetime)


@router.get("")
def list_freshness(repo: FreshnessRepoDep) -> list[SourceFreshnessOut]:
    """Data do último dado de cada fonte e se ela está atrasada.

    `stale` indica coleta parada ou atrasada; os dados antigos continuam
    disponíveis nas demais rotas.
    """
    now = _now()
    return [
        _describe(source, repo.last_timestamp(source.table, source.column), now)
        for source in _SOURCES
    ]


def _describe(source: _Source, raw: str | None, now: datetime) -> SourceFreshnessOut:
    if raw is None:
        return SourceFreshnessOut(
            source=source.name, stale_after_hours=source.stale_after_hours, status="empty"
        )
    last = _datetime.validate_python(raw)
    if last.tzinfo is None:  # colunas `timestamp` sem fuso guardam UTC
        last = last.replace(tzinfo=timezone.utc)
    is_stale = now - last > timedelta(hours=source.stale_after_hours)
    return SourceFreshnessOut(
        source=source.name,
        last_data_at=last,
        stale_after_hours=source.stale_after_hours,
        status="stale" if is_stale else "fresh",
    )


def _now() -> datetime:
    return datetime.now(timezone.utc)
