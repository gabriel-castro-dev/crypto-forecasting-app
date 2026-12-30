"""Trading sessions: B3 has a calendar; in crypto every UTC day is a session."""

from bisect import bisect_right
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache

import exchange_calendars
import numpy as np
import pandas as pd

from app.market_data.models import Market

HISTORY_START = date(2016, 1, 1)
# Como a biblioteca chama cada feriado, e como a pessoa o conhece.
_HOLIDAYS = {
    "Dia da Confraternizacao Universal": "Feriado de Ano-Novo",
    "Ano Novo": "Último dia do ano",
    "Carnaval Segunda": "Carnaval",
    "Carnaval Terca": "Carnaval",
    "Good Friday": "Sexta-feira Santa",
    "Tiradentes": "Feriado de Tiradentes",
    "Dia Trabalho": "Dia do Trabalho",
    "Corpus Christi": "Corpus Christi",
    "Independencia": "Dia da Independência",
    "Nossa Senhora de Aparecida": "Dia de Nossa Senhora Aparecida",
    "Dia dos Finados": "Dia de Finados",
    "Proclamacao da Republica": "Proclamação da República",
    "Dia Nacional de Zumbi e da Consciencia Negra": "Dia da Consciência Negra",
    "Vespera Natal": "Véspera de Natal",
    "Natal": "Natal",
}
# O leilão de fechamento e a fonte demoram a publicar o preço final.
_SETTLEMENT = timedelta(minutes=30)


@lru_cache(maxsize=1)
def _calendar() -> exchange_calendars.ExchangeCalendar:
    return exchange_calendars.get_calendar("BVMF", start=HISTORY_START.isoformat())


def _closes() -> pd.Series:
    """Closing instant (UTC) of each session, indexed by session date."""
    return _calendar().closes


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


def sessions_between(start: date, end: date) -> int:
    """Sessions after ``start`` and up to ``end``; weekdays stand in beyond the calendar."""
    index = _closes().index
    first, last = (index.searchsorted(pd.Timestamp(day), side="right") for day in (start, end))
    beyond = max(start, index[-1].date()) + timedelta(days=1)
    weekdays = np.busday_count(beyond, end + timedelta(days=1)) if end >= beyond else 0
    return max(int(last - first) + int(weekdays), 0)


def opening(market: Market, day: date) -> datetime:
    """Instant (UTC) at which the session ``day`` opens."""
    if market is Market.CRYPTO:
        return datetime.combine(day, time.min, timezone.utc)
    return _calendar().opens[pd.Timestamp(day)].to_pydatetime()


def first_session_after(market: Market, moment: datetime) -> date:
    """First session that opens after ``moment``: its price is still unknown to everyone."""
    if market is Market.CRYPTO:
        return moment.astimezone(timezone.utc).date() + timedelta(days=1)
    opens = _calendar().opens
    return opens.index[opens.searchsorted(pd.Timestamp(moment), side="right")].date()


def session_hours(day: date) -> tuple[datetime, datetime]:
    """Opening and closing instants (UTC) of the B3 session ``day``."""
    closing = _closes()[pd.Timestamp(day)].to_pydatetime()
    return opening(Market.B3, day), closing


def session_open_or_next(now: datetime) -> date:
    """B3 session in progress, or the next one: the first that has not closed yet."""
    closes = _closes()
    return closes.index[closes.searchsorted(pd.Timestamp(now), side="right")].date()


def closing_reason(day: date) -> str | None:
    """Why B3 does not open on ``day``, in Portuguese; ``None`` in a session."""
    calendar = _calendar()
    moment = pd.Timestamp(day)
    if calendar.is_session(moment):
        return None
    if day.weekday() >= 5:
        return "Fim de semana"
    names = calendar.regular_holidays.holidays(moment, moment, return_name=True)
    return _HOLIDAYS.get(names.iloc[0], "Feriado") if len(names) else "Sem pregão"


def is_session_open(now: datetime) -> bool:
    opens_at, closes_at = session_hours(session_open_or_next(now))
    return opens_at <= now < closes_at


def last_session(market: Market, until: date, opened_by: datetime | None = None) -> date | None:
    """Last session up to ``until`` and, when given, already open at ``opened_by``."""
    if market is Market.CRYPTO:
        opened_on = opened_by and opened_by.astimezone(timezone.utc).date()
        return min(until, opened_on or until)
    opens = _calendar().opens
    opens = opens[opens.index <= pd.Timestamp(until)]
    if opened_by is not None:
        opens = opens[opens <= pd.Timestamp(opened_by)]
    return opens.index[-1].date() if len(opens) else None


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
