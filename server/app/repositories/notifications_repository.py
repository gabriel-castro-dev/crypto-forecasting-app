"""Which notices the signed-in person already read (RLS)."""

from collections.abc import Collection

from app.repositories.base import BaseRepository


class NotificationsRepository(BaseRepository):
    _TABLE = "notification_reads"

    def read_keys(self) -> set[str]:
        """Keys of what was read; the database keeps the 500 most recent."""
        rows = self.supabase.table(self._TABLE).select("key").execute().data
        return {row["key"] for row in rows}

    def mark_read(self, keys: Collection[str]) -> None:
        """Store the keys; one already read keeps its date."""
        self.supabase.table(self._TABLE).upsert(
            [{"key": key} for key in sorted(set(keys))],
            on_conflict="user_id,key",
            ignore_duplicates=True,
        ).execute()

    def export(self) -> dict[str, list[dict]]:
        query = self.supabase.table(self._TABLE).select("key,read_at").order("key")
        return {self._TABLE: query.execute().data}
