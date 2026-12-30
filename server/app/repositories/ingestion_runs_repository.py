"""History of ingestion job executions."""

from datetime import datetime

from app.repositories.base import BaseRepository


class IngestionRunsRepository(BaseRepository):
    def record(
        self,
        job: str,
        started_at: datetime,
        finished_at: datetime,
        rows_written: int = 0,
        details: dict | None = None,
        error: str | None = None,
    ) -> None:
        self.supabase.table("ingestion_runs").insert(
            {
                "job": job,
                "started_at": started_at.isoformat(),
                "finished_at": finished_at.isoformat(),
                "rows_written": rows_written,
                "details": details or {},
                "error": error,
            }
        ).execute()

    def last_success(self, job: str) -> datetime | None:
        """Start of the newest execution that ended without error."""
        rows = (
            self.supabase.table("ingestion_runs")
            .select("started_at")
            .eq("job", job)
            .is_("error", "null")
            .order("started_at", desc=True)
            .limit(1)
            .execute()
        ).data
        return datetime.fromisoformat(rows[0]["started_at"]) if rows else None

    def splits_since(self, start: datetime) -> list[dict]:
        """Splits found by the ``b3-daily`` runs since ``start``."""
        rows = (
            self.supabase.table("ingestion_runs")
            .select("splits:details->splits")
            .eq("job", "b3-daily")
            .gte("started_at", start.isoformat())
            .order("started_at")
            .execute()
        ).data
        return [split for row in rows for split in row["splits"] or []]
