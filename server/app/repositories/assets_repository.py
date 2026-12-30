"""Reads and writes for the assets reference table."""

from dataclasses import asdict

from app.market_data.models import AssetProfile, ListedAsset, Market
from app.repositories.base import BaseRepository


class AssetsRepository(BaseRepository):
    _TABLE = "assets"

    def list_active(self, market: Market) -> list[dict]:
        """Assets that receive a price every day."""
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select("id,symbol,asset_class,isin")
                .eq("market", market)
                .eq("is_active", True)
                .order("symbol")
            )
        )

    def list_issuers(self, market: Market) -> list[str]:
        """CNPJ of every company with an asset that receives a price."""
        rows = self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select("cnpj")
                .eq("market", market)
                .eq("is_active", True)
                .not_.is_("cnpj", "null")
                .order("id")
            )
        )
        return sorted({row["cnpj"] for row in rows})

    def save_profile(self, asset_id: int, profile: AssetProfile) -> None:
        """Store what the source informed; what it did not inform stays as it was."""
        known = {name: value for name, value in asdict(profile).items() if value is not None}
        if known:
            self.supabase.table(self._TABLE).update(known).eq("id", asset_id).execute()

    def search(
        self, market: Market, asset_class: str | None, text: str | None, limit: int
    ) -> list[dict]:
        """Assets by class and by a piece of the symbol or name.

        ``text`` must already be free of quotes and backslashes: it is placed
        inside a quoted PostgREST filter value.
        """
        query = self.supabase.table(self._TABLE).select("*").eq("market", market)
        if asset_class is not None:
            query = query.eq("asset_class", asset_class)
        if text:
            query = query.or_(f'symbol.ilike."%{text}%",name.ilike."%{text}%"')
        return query.order("symbol").limit(limit).execute().data

    def find(self, market: Market, symbol: str) -> dict | None:
        rows = (
            self.supabase.table(self._TABLE)
            .select("*")
            .eq("market", market)
            .eq("symbol", symbol)
            .limit(1)
            .execute()
        ).data
        return rows[0] if rows else None

    def replace_forecast_universe(self, market: Market, universe: list[ListedAsset]) -> list[str]:
        """Make ``universe`` the only assets of ``market`` with forecasts.

        Assets that leave keep their history and their daily price.

        Returns:
            Symbols that left the universe.
        """
        table = self.supabase.table
        rows = [
            {
                "market": market,
                "symbol": asset.symbol,
                "name": asset.name,
                "asset_class": asset.asset_class,
                "forecast_enabled": True,
                "is_active": True,
            }
            for asset in universe
        ]
        self._upsert_in_batches(self._TABLE, rows, on_conflict="market,symbol")
        enabled = (
            table(self._TABLE)
            .select("symbol")
            .eq("market", market)
            .eq("forecast_enabled", True)
            .execute()
        ).data
        leaving = sorted({row["symbol"] for row in enabled} - {asset.symbol for asset in universe})
        if leaving:
            table(self._TABLE).update({"forecast_enabled": False}).eq("market", market).in_(
                "symbol", leaving
            ).execute()
        return leaving
