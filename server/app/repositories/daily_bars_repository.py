"""Reads and writes for the daily bars of session-based markets."""

from collections import defaultdict
from collections.abc import Collection
from dataclasses import asdict
from datetime import date

from app.market_data.models import DailyBar
from app.repositories.base import BaseRepository


class DailyBarsRepository(BaseRepository):
    _TABLE = "daily_bars"

    def closes_since(self, start: date) -> dict[int, dict[date, tuple[float, float]]]:
        """``{asset_id: {trade_date: (close, adj_close)}}`` for every asset."""
        rows = self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select("asset_id,trade_date,close,adj_close")
                .gte("trade_date", start.isoformat())
                .order("asset_id")
                .order("trade_date")
            )
        )
        closes: dict[int, dict[date, tuple[float, float]]] = defaultdict(dict)
        for row in rows:
            day = date.fromisoformat(row["trade_date"])
            closes[row["asset_id"]][day] = (row["close"], row["adj_close"])
        return dict(closes)

    def closes_by_asset(
        self, asset_ids: Collection[int], start: date
    ) -> dict[int, list[tuple[date, float, float]]]:
        """``{asset_id: [(trade_date, close, adj_close), ...]}`` since ``start``, oldest first."""
        if not asset_ids:
            return {}
        data = (
            self.supabase.rpc(
                "asset_closes",
                {"p_asset_ids": sorted(asset_ids), "p_start": start.isoformat()},
            )
            .execute()
            .data
        )
        return {
            int(asset_id): [(date.fromisoformat(day), close, adj) for day, close, adj in bars]
            for asset_id, bars in data.items()
        }

    def upsert(self, asset_id: int, bars: list[DailyBar], source: str) -> int:
        """Store bars oldest first.

        The order matters: if a full reload stops halfway, the recent rows still
        hold the old adjustment, so the next run detects it and reloads again.
        """
        rows = [
            {
                **asdict(bar),
                "asset_id": asset_id,
                "trade_date": bar.trade_date.isoformat(),
                "source": source,
            }
            for bar in sorted(bars, key=lambda bar: bar.trade_date)
        ]
        self._upsert_in_batches(self._TABLE, rows, on_conflict="asset_id,trade_date")
        return len(rows)

    def history(self, asset_id: int, start: date) -> list[dict]:
        """Every bar of one asset since ``start``, oldest first."""
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select("trade_date,open,high,low,close,adj_close,volume")
                .eq("asset_id", asset_id)
                .gte("trade_date", start.isoformat())
                .order("trade_date")
            )
        )

    def session_bars(self, asset_id: int, start: date) -> list[dict]:
        """Same as ``history``, with ``trade_date`` as a date."""
        return [
            {**row, "trade_date": date.fromisoformat(row["trade_date"])}
            for row in self.history(asset_id, start)
        ]

    def query(self, asset_id: int, limit: int, start: date | None, end: date | None) -> list[dict]:
        """Bars of one asset, newest first."""
        query = (
            self.supabase.table(self._TABLE)
            .select("*")
            .eq("asset_id", asset_id)
            .order("trade_date", desc=True)
            .limit(limit)
        )
        if start is not None:
            query = query.gte("trade_date", start.isoformat())
        if end is not None:
            query = query.lte("trade_date", end.isoformat())
        return query.execute().data
