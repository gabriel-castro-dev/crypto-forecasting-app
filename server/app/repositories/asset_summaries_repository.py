"""Reads for the last closed day of each asset."""

from app.market_data.models import Market
from app.repositories.base import BaseRepository


class AssetSummariesRepository(BaseRepository):
    """Reads ``asset_daily_summary``, a view that does the 12-month maths in Postgres."""

    def list_market(self, market: Market) -> list[dict]:
        return self._fetch_all(
            lambda: (
                self.supabase.table("asset_daily_summary")
                .select("*")
                .eq("market", market)
                .order("symbol")
            )
        )
