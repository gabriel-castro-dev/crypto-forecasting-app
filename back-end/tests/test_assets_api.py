"""Offline tests for the asset and benchmark endpoints."""

import unittest
from unittest.mock import MagicMock

from test_api import ApiTestBase

_ASSET = {
    "id": 1,
    "market": "b3",
    "symbol": "PETR4",
    "name": "Petrobras",
    "asset_class": "stock",
    "currency": "BRL",
    "forecast_enabled": True,
}
_BAR = {
    "asset_id": 1,
    "trade_date": "2026-12-28",
    "open": 41.0,
    "high": 41.7,
    "low": 40.9,
    "close": 41.6,
    "adj_close": 41.6,
    "volume": 48807000,
    "source": "yahoo",
}


class AssetEndpointTests(ApiTestBase):
    def _client(self, **tables):
        """Client whose Supabase answers each table with its own rows."""
        client, supabase, _ = self._authed_client([])
        self.builders = {}
        for name, rows in tables.items():
            builder = MagicMock()
            for method in ("select", "eq", "gte", "lte", "or_", "order", "limit"):
                getattr(builder, method).return_value = builder
            builder.execute.return_value.data = rows
            self.builders[name] = builder
        supabase.table.side_effect = self.builders.__getitem__
        return client

    def test_routes_require_a_token(self):
        from fastapi.testclient import TestClient

        client = TestClient(self.app)
        for path in ("/assets", "/assets/b3/PETR4", "/assets/b3/PETR4/bars", "/benchmarks/CDI"):
            self.assertEqual(client.get(f"/api/v1{path}").status_code, 401, path)

    def test_search_filters_by_class_and_text(self):
        client = self._client(assets=[_ASSET])
        response = client.get("/api/v1/assets?class=stock&q=petr")
        self.assertEqual(response.json()[0]["symbol"], "PETR4")
        self.assertNotIn("id", response.json()[0])
        self.builders["assets"].eq.assert_any_call("asset_class", "stock")
        self.builders["assets"].or_.assert_called_once_with(
            'symbol.ilike."%petr%",name.ilike."%petr%"'
        )

    def test_search_text_cannot_escape_the_filter(self):
        client = self._client(assets=[])
        response = client.get("/api/v1/assets", params={"q": 'x",market.eq."crypto'})
        self.assertEqual(response.status_code, 422)

    def test_detail_brings_the_latest_session(self):
        body = self._client(assets=[_ASSET], daily_bars=[_BAR]).get("/api/v1/assets/b3/petr4")
        self.assertEqual(body.json()["last_bar"]["trade_date"], "2026-12-28")
        self.builders["assets"].eq.assert_any_call("symbol", "PETR4")

    def test_asset_without_prices_yet_has_no_latest_session(self):
        body = self._client(assets=[_ASSET], daily_bars=[]).get("/api/v1/assets/b3/PETR4").json()
        self.assertIsNone(body["last_bar"])

    def test_unknown_asset_is_404(self):
        client = self._client(assets=[], symbols_with_tracking=[])
        for market in ("b3", "crypto"):
            self.assertEqual(client.get(f"/api/v1/assets/{market}/XXXX/bars").status_code, 404)

    def test_crypto_answers_in_the_same_shape(self):
        kline = {
            "symbol": "BTCUSDT",
            "open_time": "2026-12-28T00:00:00+00:00",
            "open": 1.0,
            "high": 2.0,
            "low": 0.5,
            "close": 1.5,
            "volume": 10.5,
        }
        client = self._client(
            symbols_with_tracking=[{"symbol": "BTCUSDT", "tracked": True}], klines_1d=[kline]
        )
        listed = client.get("/api/v1/assets?market=crypto&q=btc").json()
        self.assertEqual((listed[0]["symbol"], listed[0]["asset_class"]), ("BTCUSDT", "crypto"))
        bars = client.get("/api/v1/assets/crypto/BTCUSDT/bars?end=2026-12-28").json()
        self.assertEqual((bars[0]["trade_date"], bars[0]["adj_close"]), ("2026-12-28", 1.5))
        # O dia final entra inteiro na busca.
        self.assertTrue(
            self.builders["klines_1d"].lte.call_args.args[1].startswith("2026-12-28T23:59")
        )

    def test_benchmark_values(self):
        row = {"code": "CDI", "date": "2026-12-28", "value": 0.050788, "source": "bcb"}
        client = self._client(benchmark_values=[row])
        self.assertEqual(client.get("/api/v1/benchmarks/CDI").json()[0]["value"], 0.050788)
        self.assertEqual(client.get("/api/v1/benchmarks/SELIC").status_code, 422)


if __name__ == "__main__":
    unittest.main()
