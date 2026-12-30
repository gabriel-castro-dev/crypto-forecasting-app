"""Summary of the last B3 session: numbers of ours and headlines of the newspapers.

Prices of a session are stored in the next morning, and prices of the current day are not
shown without a contract with B3 (ADR-0015). So, in the evening, the session that has just
closed has only headlines, and the answer says so.
"""

from datetime import date, datetime, time, timedelta, timezone

from postgrest.exceptions import APIError

from app.market_data.calendar import (
    closed_sessions,
    closing_reason,
    first_session_after,
    opening,
    session_closes,
)
from app.market_data.models import Benchmark, Market
from app.repositories.asset_summaries_repository import AssetSummariesRepository
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.repositories.errors import is_missing_column, is_missing_table
from app.repositories.news_repository import NewsRepository
from app.schemas import market_session as out
from app.schemas.news import NewsItemOut
from app.services.asset_lists import AssetList, rank, reference_session
from app.services.news_service import news_item
from app.services.official_dollar import OfficialDollar
from app.services.portfolio_service import PortfolioService
from app.services.wealth_service import exchange_day

_BRASILIA = timezone(timedelta(hours=-3))
_MOVERS = 4
_HEADLINES = 5


class MarketSessionService:
    """
    Args:
        shows_today: Whether prices of the current day may be shown.
    """

    def __init__(
        self,
        summaries: AssetSummariesRepository,
        benchmarks: BenchmarksRepository,
        news: NewsRepository,
        dollar: OfficialDollar,
        portfolios: PortfolioService,
        shows_today: bool = False,
        now: datetime | None = None,
    ):
        self._summaries = summaries
        self._benchmarks = benchmarks
        self._news = news
        self._dollar = dollar
        self._portfolios = portfolios
        self._shows_today = shows_today
        self._now = now or datetime.now(timezone.utc)
        self._today = self._now.astimezone(_BRASILIA).date()

    def last(self, portfolio_id: str | None = None) -> out.MarketSessionOut:
        """
        Raises:
            NotFoundError: The portfolio does not exist or belongs to someone else.
        """
        closed = closed_sessions(self._now)[-1]
        numbers = self._numbers(portfolio_id)
        is_complete = numbers is not None and numbers.session_date == closed
        reason = closing_reason(self._today)
        return out.MarketSessionOut(
            status=out.SessionStatus.COMPLETE if is_complete else out.SessionStatus.HEADLINES_ONLY,
            closed_session=closed,
            today=out.TodayOut(
                date=self._today,
                has_session=reason is None,
                closed_reason=reason,
                next_opening=opening(Market.B3, first_session_after(Market.B3, self._now)),
            ),
            numbers=numbers,
            headlines=self._headlines(closed),
        )

    def indexes(self) -> out.MarketIndexesOut | None:
        """Index and dollar of the last session with prices, in a single read."""
        latest = self._today if self._shows_today else self._today - timedelta(days=1)
        points = self._benchmarks.query(Benchmark.IBOV, limit=2, end=latest)
        if not points:
            return None
        session = date.fromisoformat(points[0]["date"])
        return out.MarketIndexesOut(
            session_date=session, ibovespa=_index(points), dollar=self._dollar_on(session)
        )

    def _numbers(self, portfolio_id: str | None) -> out.SessionNumbersOut | None:
        rows = self._summaries.list_market(Market.B3)
        if not rows:
            return None
        session = date.fromisoformat(reference_session(rows))
        if session >= self._today and not self._shows_today:
            return None
        return out.SessionNumbersOut(
            session_date=session,
            ibovespa=self._ibovespa(session),
            dollar=self._dollar_on(session),
            gainers=_movers(rows, AssetList.GAINERS),
            losers=_movers(rows, AssetList.LOSERS),
            portfolio=self._portfolio(portfolio_id, session) if portfolio_id else None,
        )

    def _ibovespa(self, session: date) -> out.IndexOut | None:
        points = self._benchmarks.query(Benchmark.IBOV, limit=2, end=session)
        if not points or points[0]["date"] != session.isoformat():
            return None
        return _index(points)

    def _dollar_on(self, session: date) -> out.DollarOut | None:
        found = self._dollar.on(session)
        if found is None:
            return None
        rate, change = found
        return out.DollarOut(rate=rate, change_pct=None if change is None else round(change, 2))

    def _portfolio(self, portfolio_id: str, session: date):
        change = exchange_day(self._portfolios.reading(portfolio_id, session))
        return change if change and change.session_date == session and change.items else None

    def _headlines(self, session: date) -> list[NewsItemOut]:
        end = datetime.combine(session + timedelta(days=1), time.min, _BRASILIA)
        try:
            rows = self._news.closing_headlines(session_closes()[session], end, _HEADLINES)
        except APIError as error:
            # Sem as notícias, os números continuam úteis.
            if not (is_missing_table(error) or is_missing_column(error)):
                raise
            return []
        return [news_item(row) for row in rows]


def _index(points: list[dict]) -> out.IndexOut:
    """``points``: the session and the one before it, newest first."""
    value = points[0]["value"]
    change = round(100 * (value / points[1]["value"] - 1), 2) if len(points) > 1 else None
    return out.IndexOut(points=value, change_pct=change)


def _movers(rows: list[dict], kind: AssetList) -> list[out.SessionMoverOut]:
    return [
        out.SessionMoverOut.model_validate(row | {"change_pct": round(row["change_pct"], 2)})
        for row in rank(rows, kind)[:_MOVERS]
    ]
