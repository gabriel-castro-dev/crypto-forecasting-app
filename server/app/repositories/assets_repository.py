"""Reads and writes for the assets reference table."""

from collections.abc import Collection
from dataclasses import asdict

from app.market_data.models import AssetProfile, ListedAsset, Market
from app.repositories.base import BaseRepository


class AssetsRepository(BaseRepository):
    _TABLE = "assets"
    # O filtro vai na URL, que tem tamanho limitado.
    _FILTER_BATCH_SIZE = 200

    def list_active(self, market: Market) -> list[dict]:
        """Assets that receive a price every day."""
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select("id,symbol,asset_class,isin,forecast_enabled")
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

    def list_followed(self, market: Market) -> list[dict]:
        """Symbol and issuer CNPJ, when known, of the assets that receive a price."""
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select("symbol,cnpj")
                .eq("market", market)
                .eq("is_active", True)
                .order("symbol")
            )
        )

    def save_profile(self, asset_id: int, profile: AssetProfile) -> None:
        """Store what the source informed; what it did not inform stays as it was."""
        known = {name: value for name, value in asdict(profile).items() if value is not None}
        if known:
            self.supabase.table(self._TABLE).update(known).eq("id", asset_id).execute()

    def list_forecast_universe(self, market: Market) -> list[dict]:
        """Assets that receive forecasts."""
        return self._fetch_all(
            lambda: (
                self.supabase.table(self._TABLE)
                .select("id,symbol,asset_class")
                .eq("market", market)
                .eq("forecast_enabled", True)
                .order("symbol")
            )
        )

    def list_priced_outside_universe(self, market: Market) -> list[dict]:
        """Assets with a daily price and no model: held by someone, or once in the universe."""
        return [row for row in self.list_active(market) if not row["forecast_enabled"]]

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

    def find_by_symbols(self, market: Market, symbols: Collection[str]) -> list[dict]:
        return self._find_many("symbol", sorted(symbols), market)

    def find_by_ids(self, asset_ids: Collection[int]) -> list[dict]:
        return self._find_many("id", sorted(asset_ids))

    def _find_many(self, column: str, values: list, market: Market | None = None) -> list[dict]:
        rows: list[dict] = []
        for start in range(0, len(values), self._FILTER_BATCH_SIZE):
            query = (
                self.supabase.table(self._TABLE)
                .select("*")
                .in_(column, values[start : start + self._FILTER_BATCH_SIZE])
            )
            rows += (query.eq("market", market) if market else query).execute().data
        return rows

    def register_listed(self, market: Market, listed: Collection[ListedAsset]) -> None:
        """Add the assets that are not registered yet, without price or forecast.

        They let a person find any listed asset for a portfolio; the price starts to be
        collected when someone holds it.
        """
        rows = [
            {
                "market": market,
                "symbol": asset.symbol,
                "name": asset.name,
                "asset_class": asset.asset_class,
                "is_active": False,
            }
            for asset in listed
        ]
        for start in range(0, len(rows), self._UPSERT_BATCH_SIZE):
            self.supabase.table(self._TABLE).upsert(
                rows[start : start + self._UPSERT_BATCH_SIZE],
                on_conflict="market,symbol",
                ignore_duplicates=True,
            ).execute()

    def activate_held(self) -> int:
        """Start collecting the price of assets that entered some portfolio."""
        return self.supabase.rpc("activate_held_assets", {}).execute().data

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
