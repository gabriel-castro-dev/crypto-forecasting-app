"""Published forecasts per asset and horizon, and what happened afterwards.

Rows are only ever inserted: a published forecast is never changed or removed.
"""

from datetime import date

from app.market_data.models import Market
from app.repositories.base import BaseRepository

# Método da faixa histórica, em ``range_model``. As publicadas como "historical", até 30/12/2026,
# eram centradas na alta ou na queda passada do ativo.
CENTERED = "historical-centered"
# Final do nome na faixa de ativo fora do universo, em todos os métodos: ela serve à carteira de
# quem o tem, e não ao placar.
OUTSIDE_UNIVERSE = "outside-universe"
CENTERED_OUTSIDE_UNIVERSE = f"{CENTERED}-{OUTSIDE_UNIVERSE}"


class AssetForecastsRepository(BaseRepository):
    _VERSIONS = "asset_model_versions"
    _FORECASTS = "asset_forecasts"
    _OUTCOMES = "asset_forecast_outcomes"

    def publish(self, version: dict, forecasts: list[dict]) -> None:
        """Store one run. Forecasts already published for the same origin are kept."""
        self._insert_new(self._VERSIONS, [version], "model_version")
        self._insert_new(self._FORECASTS, forecasts, "asset_id,origin_date,horizon_sessions")

    def due_without_outcome(self, since: date, until: date) -> list[dict]:
        """Forecasts whose horizon ended in the period and were not compared yet.

        Those of assets outside the universe are never compared: the scorecard counts every
        comparison, and must keep measuring the same set of assets.
        """
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._FORECASTS)
                .select(
                    "id,asset_id,origin_date,horizon_sessions,return_q10,return_q90,"
                    f"{self._OUTCOMES}(forecast_id)"
                )
                .is_(self._OUTCOMES, "null")
                .not_.like("range_model", f"%{OUTSIDE_UNIVERSE}")
                .gte("target_date", since.isoformat())
                .lte("target_date", until.isoformat())
                .order("id")
            )
        )

    def record_outcomes(self, outcomes: list[dict]) -> None:
        self._insert_new(self._OUTCOMES, outcomes, "forecast_id")

    def latest(self, asset_ids: list[int]) -> list[dict]:
        """Forecasts from the most recent origin among these assets.

        An asset whose last forecast is older than that origin is left out.
        """
        return self._newest(asset_ids)

    def latest_before(self, asset_ids: list[int], day: str) -> list[dict]:
        """What ``latest`` answered until the session before ``day``."""
        return self._newest(asset_ids, before=day)

    def _newest(self, asset_ids: list[int], before: str | None = None) -> list[dict]:
        query = (
            self.supabase.table(self._FORECASTS).select("origin_date").in_("asset_id", asset_ids)
        )
        if before is not None:
            query = query.lt("origin_date", before)
        newest = query.order("origin_date", desc=True).limit(1).execute().data
        if not newest:
            return []
        return self._of_assets("*", asset_ids, "origin_date", newest[0]["origin_date"])

    def ended_on(self, asset_ids: list[int], day: str) -> list[dict]:
        """Forecasts of these assets for the session ``day``, with ``outcome`` (or ``None``)."""
        return self._of_assets(f"*,outcome:{self._OUTCOMES}(*)", asset_ids, "target_date", day)

    def missed_ranges(self, asset_ids: list[int], start: date, until: date) -> list[dict]:
        """Forecasts that ended in the period with the price out of the range, oldest first,
        with ``outcome``."""
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._FORECASTS)
                .select(f"*,outcome:{self._OUTCOMES}!inner(*)")
                .in_("asset_id", asset_ids)
                .gte("target_date", start.isoformat())
                .lte("target_date", until.isoformat())
                .eq("outcome.in_range", False)
                .order("target_date")
                .order("horizon_sessions")
                .order("asset_id")
            )
        )

    def since(self, asset_ids: list[int], start: date, horizon: int) -> list[dict]:
        """Forecasts of one horizon made from ``start`` on, by asset, oldest first."""
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._FORECASTS)
                .select("*")
                .in_("asset_id", asset_ids)
                .eq("horizon_sessions", horizon)
                .gte("origin_date", start.isoformat())
                .order("asset_id")
                .order("origin_date")
            )
        )

    def scorecard(self, market: Market) -> list[dict]:
        """Hits per horizon, shortest first."""
        return (
            self.supabase.table("asset_forecast_scorecard")
            .select("*")
            .eq("market", market)
            .order("horizon_sessions")
            .execute()
        ).data

    def last_ended(self, market: Market, limit: int) -> list[dict]:
        """Compared forecasts, most recent first, with ``outcome`` and ``asset``."""
        return (
            self.supabase.table(self._FORECASTS)
            .select(f"*,outcome:{self._OUTCOMES}!inner(*),asset:assets!inner(symbol,market)")
            .eq("asset.market", market)
            .order("target_date", desc=True)
            .order("id")
            .limit(limit)
            .execute()
        ).data

    def _of_assets(self, columns: str, asset_ids: list[int], date_column: str, day: str) -> list:
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._FORECASTS)
                .select(columns)
                .in_("asset_id", asset_ids)
                .eq(date_column, day)
                .order("asset_id")
                .order("horizon_sessions")
            )
        )

    def _insert_new(self, table: str, rows: list[dict], key: str) -> None:
        for start in range(0, len(rows), self._UPSERT_BATCH_SIZE):
            self.supabase.table(table).upsert(
                rows[start : start + self._UPSERT_BATCH_SIZE],
                on_conflict=key,
                ignore_duplicates=True,
            ).execute()
