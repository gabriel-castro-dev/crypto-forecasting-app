"""Published forecasts per asset and horizon, and what happened afterwards.

Rows are only ever inserted: a published forecast is never changed or removed.
"""

from datetime import date

from app.repositories.base import BaseRepository


class AssetForecastsRepository(BaseRepository):
    _VERSIONS = "asset_model_versions"
    _FORECASTS = "asset_forecasts"
    _OUTCOMES = "asset_forecast_outcomes"

    def publish(self, version: dict, forecasts: list[dict]) -> None:
        """Store one run. Forecasts already published for the same origin are kept."""
        self._insert_new(self._VERSIONS, [version], "model_version")
        self._insert_new(self._FORECASTS, forecasts, "asset_id,origin_date,horizon_sessions")

    def due_without_outcome(self, since: date, until: date) -> list[dict]:
        """Forecasts whose horizon ended in the period and were not compared yet."""
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._FORECASTS)
                .select(
                    "id,asset_id,origin_date,horizon_sessions,return_q10,return_q90,"
                    f"{self._OUTCOMES}(forecast_id)"
                )
                .is_(self._OUTCOMES, "null")
                .gte("target_date", since.isoformat())
                .lte("target_date", until.isoformat())
                .order("id")
            )
        )

    def record_outcomes(self, outcomes: list[dict]) -> None:
        self._insert_new(self._OUTCOMES, outcomes, "forecast_id")

    def latest(self, asset_id: int) -> list[dict]:
        """Forecasts of the most recent origin of one asset, shortest horizon first."""
        rows = (
            self.supabase.table(self._FORECASTS)
            .select("*")
            .eq("asset_id", asset_id)
            .order("origin_date", desc=True)
            .order("horizon_sessions")
            .limit(3)
            .execute()
        ).data
        return [row for row in rows if row["origin_date"] == rows[0]["origin_date"]]

    def ended_on(self, asset_id: int, day: str) -> list[dict]:
        """Forecasts of one asset for the session ``day``, with ``outcome`` (or ``None``)."""
        return (
            self.supabase.table(self._FORECASTS)
            .select(f"*,outcome:{self._OUTCOMES}(*)")
            .eq("asset_id", asset_id)
            .eq("target_date", day)
            .order("horizon_sessions")
            .execute()
        ).data

    def scorecard(self) -> list[dict]:
        return (
            self.supabase.table("asset_forecast_scorecard")
            .select("*")
            .order("market")
            .order("horizon_sessions")
            .order("range_is_fallback")
            .execute()
        ).data

    def _insert_new(self, table: str, rows: list[dict], key: str) -> None:
        for start in range(0, len(rows), self._UPSERT_BATCH_SIZE):
            self.supabase.table(table).upsert(
                rows[start : start + self._UPSERT_BATCH_SIZE],
                on_conflict=key,
                ignore_duplicates=True,
            ).execute()
