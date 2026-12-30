"""B3 trading sessions."""

from bisect import bisect_right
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


def session_closes() -> dict[date, datetime]:
    """Closing instant (UTC) of every session, past and scheduled (about a year ahead)."""
    return {session.date(): close.to_pydatetime() for session, close in _closes().items()}


def next_session(day: date) -> date | None:
    """First session after ``day``; ``None`` outside the calendar."""
    sessions = _closes().index
    position = bisect_right(sessions, pd.Timestamp(day))
    if day < HISTORY_START or position == len(sessions):
        return None
    return sessions[position].date()


def session_after(day: date, count: int) -> date:
    """The ``count``-th session after the session ``day``, holidays included in the skip."""
    sessions = _closes().index
    return sessions[sessions.get_loc(pd.Timestamp(day)) + count].date()


# A B3 liquida ações, FIIs, ETFs e BDRs em D+2 desde 27/05/2019; antes era D+3. A mudança
# para D+1 está prevista para fevereiro de 2028, ainda sem data oficial.
_TWO_DAY_SETTLEMENT_START = date(2019, 5, 27)


def settlement_date(trade_date: date) -> date:
    """Session on which a trade made on ``trade_date`` changes the custody at B3."""
    return _shift(trade_date, 2 if trade_date >= _TWO_DAY_SETTLEMENT_START else 3)


def trade_date_of(settled_on: date) -> date:
    """Session of the trade that settled on ``settled_on``: undoes ``settlement_date``."""
    candidate = _shift(settled_on, -2)
    return candidate if candidate >= _TWO_DAY_SETTLEMENT_START else _shift(settled_on, -3)


@lru_cache(maxsize=10_000)
def _shift(day: date, sessions: int) -> date:
    """Move by whole sessions; weekdays stand in for sessions outside the calendar."""
    index = _closes().index
    position = index.searchsorted(pd.Timestamp(day)) + sessions
    if index[0] <= pd.Timestamp(day) and 0 <= position < len(index):
        return index[position].date()
    return (pd.Timestamp(day) + sessions * pd.offsets.BusinessDay()).date()
