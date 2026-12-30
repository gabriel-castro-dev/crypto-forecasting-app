"""Reads and writes for benchmark series (CDI, Ibovespa)."""

from datetime import date

from app.market_data.models import Benchmark, BenchmarkPoint
from app.repositories.base import BaseRepository


class BenchmarksRepository(BaseRepository):
    _TABLE = "benchmark_values"

    def last_date(self, code: Benchmark) -> date | None:
        rows = self.query(code, limit=1)
        return date.fromisoformat(rows[0]["date"]) if rows else None

    def upsert(self, code: Benchmark, points: list[BenchmarkPoint], source: str) -> int:
        rows = [
            {"code": code, "date": point.date.isoformat(), "value": point.value, "source": source}
            for point in points
        ]
        self._upsert_in_batches(self._TABLE, rows, on_conflict="code,date")
        return len(rows)

    def history(self, code: Benchmark, start: date) -> list[tuple[date, float]]:
        """Every value since ``start``, oldest first."""
        rows = self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select("date,value")
                .eq("code", code)
                .gte("date", start.isoformat())
                .order("date")
            )
        )
        return [(date.fromisoformat(row["date"]), row["value"]) for row in rows]

    def query(
        self, code: Benchmark, limit: int, start: date | None = None, end: date | None = None
    ) -> list[dict]:
        """Values of one benchmark, newest first."""
        query = (
            self.supabase.table(self._TABLE)
            .select("*")
            .eq("code", code)
            .order("date", desc=True)
            .limit(limit)
        )
        if start is not None:
            query = query.gte("date", start.isoformat())
        if end is not None:
            query = query.lte("date", end.isoformat())
        return query.execute().data
