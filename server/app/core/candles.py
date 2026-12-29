"""Regras de vela compartilhadas por jobs de ML e API.

A coleta diária (00:05 UTC) guarda a vela do dia corrente ainda aberta — um
"close" parcial que não pode virar origem de previsão, target, realização nem
ponto observado no gráfico. Todo consumidor de ``klines_1d`` filtra por
``close_time`` (ADR-0004).
"""

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def drop_open_candles(klines: pd.DataFrame, as_of: pd.Timestamp | None) -> pd.DataFrame:
    """Mantém apenas velas com ``close_time <= as_of`` (sem close_time, mantém tudo)."""
    if as_of is None or "close_time" not in klines.columns:
        return klines
    closed = pd.to_datetime(klines["close_time"], utc=True) <= as_of
    if not closed.all():
        logger.info("%s velas ainda abertas em %s ignoradas.", int((~closed).sum()), as_of)
    return klines[closed]


def missing_days(
    open_times: pd.Series, start: pd.Timestamp, as_of: pd.Timestamp
) -> list[pd.Timestamp]:
    """Dias UTC sem vela diária entre ``start`` e o último dia fechado em ``as_of``.

    Conta a partir da primeira vela quando o ativo foi listado depois de ``start``:
    dias anteriores à listagem não são buracos.
    """
    days = pd.DatetimeIndex(pd.to_datetime(open_times, utc=True)).normalize().unique()
    last_closed = as_of.normalize() - pd.Timedelta(days=1)
    if days.empty:
        return list(pd.date_range(start.normalize(), last_closed, freq="D"))
    first = max(start.normalize(), days.min())
    return list(pd.date_range(first, last_closed, freq="D").difference(days))
