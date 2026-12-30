"""Read endpoint telling how recent each data source is."""

from datetime import date, datetime, timedelta, timezone
from typing import NamedTuple

from fastapi import APIRouter, Depends
from postgrest.exceptions import APIError
from pydantic import TypeAdapter

from app.controllers.deps import FreshnessRepoDep, MarketSessionsRepoDep, get_claims
from app.market_data.models import Market
from app.repositories.errors import is_missing_table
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
# O resumo de 24 h é coletado uma vez por hora: 3 h toleram uma rodada descartada pelo GitHub.
_SOURCES = (
    _Source("klines_1d", "klines_1d", "open_time", 50),
    _Source("features_1d", "features_24h", "timestamp", 50),
    _Source("tickers_24h", "ticker_24hr_history", "close_time", 3),
    _Source("forecasts", "predictions", "run_at", 26),
)

# A coleta da B3 roda na manhã seguinte ao pregão, com a segunda tentativa às 13h30 UTC.
_B3_SOURCE = "b3_daily_bars"
_B3_STALE_AFTER_HOURS = 20

_datetime = TypeAdapter(datetime)


@router.get("")
def list_freshness(
    repo: FreshnessRepoDep, sessions: MarketSessionsRepoDep
) -> list[SourceFreshnessOut]:
    """Data do último dado de cada fonte e se ela está atrasada.

    `stale` indica coleta parada ou atrasada; os dados antigos continuam
    disponíveis nas demais rotas. Na B3 a idade conta desde o fechamento do primeiro
    pregão que falta, então fim de semana e feriado não contam como atraso.
    """
    now = _now()
    described = [
        _describe(source, repo.last_timestamp(source.table, source.column), now)
        for source in _SOURCES
    ]
    b3 = _describe_b3(repo, sessions, now)
    return described + [b3] if b3 else described


def _describe_b3(
    repo: FreshnessRepoDep, sessions: MarketSessionsRepoDep, now: datetime
) -> SourceFreshnessOut | None:
    """``None`` while the calendar is not in the database: the other sources still answer."""
    b3 = {"source": _B3_SOURCE, "stale_after_hours": _B3_STALE_AFTER_HOURS}
    try:
        last_bar = repo.last_timestamp("daily_bars", "trade_date")
        if last_bar is None:
            return SourceFreshnessOut(**b3, status="empty")
        closed = sessions.closed_since(Market.B3, date.fromisoformat(last_bar), now)
    except APIError as error:
        if is_missing_table(error):
            return None
        raise
    if not closed:
        return None
    last, *missing = closed
    overdue_limit = now - timedelta(hours=_B3_STALE_AFTER_HOURS)
    overdue = [s for s in missing if _datetime.validate_python(s["closes_at"]) <= overdue_limit]
    return SourceFreshnessOut(
        **b3,
        last_data_at=last["closes_at"],
        status="stale" if overdue else "fresh",
        last_session=last["session_date"],
        expected_session=(overdue or [last])[-1]["session_date"],
        sessions_behind=len(overdue),
    )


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
