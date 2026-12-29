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
