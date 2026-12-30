"""Schemas for the data-freshness endpoint."""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel

FreshnessStatus = Literal["fresh", "stale", "empty"]


class SourceFreshnessOut(BaseModel):
    """How recent one data source is.

    Attributes:
        source: Stable identifier of the source.
        last_data_at: Newest record, or ``null`` when there is none yet. For B3, the
            closing time of the newest session stored.
        stale_after_hours: Age from which the source counts as stale. For B3, hours since
            the close of the oldest session still missing.
        status: ``empty`` when nothing was ever collected.
        last_session: B3 only. Newest session stored.
        expected_session: B3 only. Newest session that should be stored by now.
        sessions_behind: B3 only. Sessions missing up to ``expected_session``.
    """

    source: str
    last_data_at: Optional[datetime] = None
    stale_after_hours: int
    status: FreshnessStatus
    last_session: Optional[date] = None
    expected_session: Optional[date] = None
    sessions_behind: Optional[int] = None
