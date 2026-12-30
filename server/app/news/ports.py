"""Interface of a news source. The job depends on it only (ADR-0006)."""

from datetime import datetime
from typing import Protocol

from app.news.models import NewsItem


class NewsProvider(Protocol):
    source: str

    def fetch(self, since: datetime) -> list[NewsItem]:
        """Items published from ``since`` until now, in any order.

        The adapter widens the period by itself when the source publishes late.

        Raises:
            MarketDataError: The source refused, failed or changed its format.
        """
        ...
