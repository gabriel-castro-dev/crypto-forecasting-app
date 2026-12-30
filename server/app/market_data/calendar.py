"""B3 trading sessions."""

from datetime import date, datetime, timedelta
from functools import lru_cache

import exchange_calendars
import pandas as pd

HISTORY_START = date(2016, 1, 1)
# O leilão de fechamento e a fonte demoram a publicar o preço final.
_SETTLEMENT = timedelta(minutes=30)


@lru_cache(maxsize=1)
def _closes() -> pd.Series:
    """Closing instant (UTC) of each session, indexed by session date."""
    return exchange_calendars.get_calendar("BVMF", start=HISTORY_START.isoformat()).closes


def closed_sessions(now: datetime) -> list[date]:
    """Sessions since ``HISTORY_START`` whose closing price is already final."""
    closes = _closes()
    return [session.date() for session in closes.index[closes + _SETTLEMENT <= now]]


def session_after(day: date, count: int) -> date:
    """The ``count``-th session after the session ``day``, holidays included in the skip."""
    sessions = _closes().index
    return sessions[sessions.get_loc(pd.Timestamp(day)) + count].date()
