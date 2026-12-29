"""Schemas for the data-freshness endpoint."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel

FreshnessStatus = Literal["fresh", "stale", "empty"]


class SourceFreshnessOut(BaseModel):
    """How recent one data source is.

    Attributes:
        source: Stable identifier of the source.
        last_data_at: Newest record, or ``null`` when there is none yet.
        stale_after_hours: Age from which the source counts as stale.
        status: ``empty`` when nothing was ever collected.
    """

    source: str
    last_data_at: Optional[datetime] = None
    stale_after_hours: int
    status: FreshnessStatus
