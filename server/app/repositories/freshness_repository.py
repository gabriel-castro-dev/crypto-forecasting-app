"""Reads the newest timestamp of each data source."""

from app.repositories.base import BaseRepository


class FreshnessRepository(BaseRepository):
    def last_timestamp(self, table: str, column: str) -> str | None:
        """Newest ``column`` value of ``table`` (``None`` when the table is empty)."""
        rows = (
            self.supabase.table(table).select(column).order(column, desc=True).limit(1).execute()
        ).data
        return rows[0][column] if rows else None
