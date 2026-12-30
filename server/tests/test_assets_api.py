"""Offline tests for the asset and benchmark endpoints."""

import math
import unittest
from datetime import date, datetime, timedelta, timezone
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


def _bars(closes, last=date(2026, 12, 29), volumes=None):
    """Bars newest first, like the database answers, from closes given oldest first."""
    days = [last - timedelta(days=n) for n in range(len(closes))]
    volumes = volumes or [1000] * len(closes)
    return [
        {
            **_BAR,
            "trade_date": day.isoformat(),
            "close": close,
            "adj_close": close,
            "volume": volume,
        }
        for day, close, volume in zip(days, reversed(closes), reversed(volumes), strict=True)
    ]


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
        for path in (
            "/assets",
            "/assets/b3/PETR4",
            "/assets/b3/PETR4/bars",
            "/assets/b3/PETR4/indicators",
            "/benchmarks/CDI",
        ):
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

    def test_search_without_market_looks_in_both(self):
        client = self._client(
            assets=[_ASSET], symbols_with_tracking=[{"symbol": "PETUSDT", "tracked": True}]
        )
        found = client.get("/api/v1/assets?q=pet").json()
        self.assertEqual(
            [(a["market"], a["symbol"]) for a in found],
            [("b3", "PETR4"), ("crypto", "PETUSDT")],
        )
        self.assertEqual(len(client.get("/api/v1/assets?q=pet&limit=1").json()), 1)

    def test_search_in_both_markets_puts_matching_symbols_first(self):
        """Quem digita "sol" quer SOLUSDT, não uma empresa com "sol" no nome."""
        by_name = {**_ASSET, "symbol": "ABCD3", "name": "Grupo Solar"}
        client = self._client(
            assets=[by_name], symbols_with_tracking=[{"symbol": "SOLUSDT", "tracked": True}]
        )
        found = client.get("/api/v1/assets?q=sol&limit=1").json()
        self.assertEqual([a["symbol"] for a in found], ["SOLUSDT"])

    def test_search_with_market_stays_in_it(self):
        client = self._client(assets=[_ASSET])  # consultar cripto quebraria aqui
        self.assertEqual(len(client.get("/api/v1/assets?market=b3&q=pet").json()), 1)

    def test_detail_brings_change_and_volatility(self):
        bars = _bars([100.0, 110.0] * 50)
        body = self._client(assets=[_ASSET], daily_bars=bars).get("/api/v1/assets/b3/PETR4").json()
        self.assertAlmostEqual(body["change_pct"], 10.0)
        self.assertEqual(body["volatility_level"], "very_high")

    def test_detail_with_short_history_has_no_volatility(self):
        bars = _bars([100.0] * 60)  # 59 retornos
        body = self._client(assets=[_ASSET], daily_bars=bars).get("/api/v1/assets/b3/PETR4").json()
        self.assertEqual((body["change_pct"], body["volatility_level"]), (0.0, None))
        single = self._client(assets=[_ASSET], daily_bars=_bars([10.0]))
        self.assertIsNone(single.get("/api/v1/assets/b3/PETR4").json()["change_pct"])

    def test_crypto_candle_still_open_is_not_a_session(self):
        now = datetime.now(timezone.utc)
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        klines = [
            {
                "symbol": "BTCUSDT",
                "open_time": (today - timedelta(days=n)).isoformat(),
                "close_time": (today - timedelta(days=n - 1, milliseconds=1)).isoformat(),
                "open": 1.0,
                "high": 200.0,
                "low": 1.0,
                "close": close,
                "volume": 1.0,
            }
            for n, close in enumerate([999.0, 105.0, 100.0])
        ]
        client = self._client(
            symbols_with_tracking=[{"symbol": "BTCUSDT", "tracked": True}], klines_1d=klines
        )
        body = client.get("/api/v1/assets/crypto/BTCUSDT").json()
        self.assertEqual(body["last_bar"]["close"], 105.0)
        self.assertAlmostEqual(body["change_pct"], 5.0)
        self.assertEqual(len(client.get("/api/v1/assets/crypto/BTCUSDT/bars?limit=1").json()), 1)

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

    def _indicators(self, bars, index=(), query=""):
        client = self._client(assets=[_ASSET], daily_bars=bars, benchmark_values=list(index))
        return client.get(f"/api/v1/assets/b3/PETR4/indicators{query}").json()

    def test_indicators_of_a_steady_climb(self):
        """Fecha em 1, 2, 3… 300: dá para conferir as médias de cabeça."""
        body = self._indicators(_bars([float(n) for n in range(1, 301)]))
        self.assertEqual(body["trade_date"], "2026-12-29")
        self.assertAlmostEqual(body["sma_20"], 290.5)  # média de 281 a 300
        self.assertAlmostEqual(body["sma_50"], 275.5)
        self.assertAlmostEqual(body["sma_200"], 200.5)
        self.assertAlmostEqual(body["deviation_sma_200_pct"], (300 / 200.5 - 1) * 100)
        self.assertAlmostEqual(body["rsi_14"], 100.0)  # só subiu
        self.assertAlmostEqual(body["macd"], 7.0, places=3)  # (26 - 12) / 2 em rampa
        self.assertAlmostEqual(body["macd_histogram"], 0.0, places=3)
        self.assertEqual(body["max_drawdown_12m_pct"], 0.0)
        self.assertEqual(body["volume_ratio"], 1.0)

    def test_drawdown_only_looks_at_the_last_twelve_months(self):
        closes = [1000.0] + [100.0] * 200 + [120.0, 90.0] + [100.0] * 60
        self.assertAlmostEqual(self._indicators(_bars(closes))["max_drawdown_12m_pct"], -25.0)

    def test_volume_ratio_compares_with_the_last_twenty_sessions(self):
        volumes = [1000] * 80 + [100] * 19 + [2100]  # média 200
        body = self._indicators(_bars([10.0] * 100, volumes=volumes))
        self.assertAlmostEqual(body["volume_ratio"], 10.5)

    def test_beta_and_volatility_against_the_index(self):
        """O ativo faz o dobro do índice em cada dia (em log), então beta 2."""
        index = [100.0 * math.exp(0.01 * (n % 3)) for n in range(120)]
        asset = [10.0 * math.exp(0.02 * (n % 3)) for n in range(120)]
        points = [
            {"code": "IBOV", "date": bar["trade_date"], "value": bar["close"], "source": "x"}
            for bar in _bars(index)
        ]
        del points[5]  # dia sem índice não pode desalinhar as séries
        body = self._indicators(_bars(asset), points)
        self.assertAlmostEqual(body["beta"], 2.0, places=6)
        self.assertEqual(body["beta_reference"], "IBOV")
        # Retornos 0,02 0,02 -0,04: desvio 0,0284 por dia, 45% ao ano.
        self.assertAlmostEqual(body["volatility_pct"], 45.0, delta=0.5)
        self.assertEqual(body["volatility_level"], "high")

    def test_history_for_the_chart_comes_newest_first_with_warm_up_as_null(self):
        body = self._indicators(_bars([float(n) for n in range(1, 61)]), query="?limit=30")
        history = body["history"]
        self.assertEqual(len(history), 30)
        self.assertEqual(history[0]["trade_date"], "2026-12-29")
        self.assertAlmostEqual(history[0]["sma_20"], 50.5)
        self.assertIsNone(history[0]["sma_200"])
        self.assertIsNone(body["sma_200"])

    def test_indicators_with_little_or_no_history_are_null(self):
        for bars in ([], _bars([10.0]), _bars([10.0] * 20)):
            with self.subTest(bars=len(bars)):
                body = self._indicators(bars)
                for field in ("macd", "volatility_pct", "volatility_level", "beta", "sma_50"):
                    self.assertIsNone(body[field], field)

    def test_crypto_beta_is_against_bitcoin(self):
        klines = [
            {**bar, "symbol": "BTCUSDT", "open_time": f"{bar['trade_date']}T00:00:00+00:00"}
            for bar in _bars([100.0, 110.0] * 50)
        ]
        client = self._client(
            symbols_with_tracking=[{"symbol": "BTCUSDT", "tracked": True}], klines_1d=klines
        )
        body = client.get("/api/v1/assets/crypto/BTCUSDT/indicators").json()
        self.assertEqual(body["beta_reference"], "BTCUSDT")
        self.assertAlmostEqual(body["beta"], 1.0)

    def test_benchmark_values(self):
        row = {"code": "CDI", "date": "2026-12-28", "value": 0.050788, "source": "bcb"}
        client = self._client(benchmark_values=[row])
        self.assertEqual(client.get("/api/v1/benchmarks/CDI").json()[0]["value"], 0.050788)
        self.assertEqual(client.get("/api/v1/benchmarks/SELIC").status_code, 422)


if __name__ == "__main__":
    unittest.main()
