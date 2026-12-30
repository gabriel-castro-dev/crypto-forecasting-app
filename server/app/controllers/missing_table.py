"""Answer for routes whose migration was not applied yet."""

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import HTTPException, status
from postgrest.exceptions import APIError

from app.repositories.base import is_missing_table


@contextmanager
def unavailable_without_table(feature: str) -> Iterator[None]:
    """Turn a missing table into a 503 of this route only."""
    try:
        yield
    except APIError as error:
        if not is_missing_table(error):
            raise
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, detail=f"{feature} not available yet"
        ) from None
