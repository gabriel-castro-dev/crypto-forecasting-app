"""Offline tests for the asset and benchmark endpoints."""

import math
import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from postgrest.exceptions import APIError
from test_api import ApiTestBase

from app.services.payouts_service import PayoutsService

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
            for method in ("select", "eq", "gte", "lte", "or_", "in_", "order", "limit", "range"):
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
            "/assets/b3/PETR4/events",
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

    def _payout(self, payment_date, amount="0.593663870000", asset_id=1, event_type="jcp"):
        return {
            "id": 1,
            "asset_id": asset_id,
            "event_type": event_type,
            "amount": amount,
            "record_date": "2025-12-22",
            "ex_date": "2025-12-23",
            "payment_date": payment_date,
            "approved_on": None,
            "source": "b3",
            "source_ref": None,
        }

    def _events(self, *rows, query="", bars=(_BAR,), asset_class="stock", splits=()):
        client = self._client(
            assets=[_ASSET | {"asset_class": asset_class}],
            corporate_events=list(rows),
            asset_splits=[{"asset_id": 1, "kind": "split"} | split for split in splits],
            daily_bars=list(bars),
        )
        with patch("app.services.payouts_service._today", return_value=date(2026, 12, 30)):
            return client.get(f"/api/v1/assets/b3/petr4/events{query}").json()

    def test_payouts_are_announced_until_the_payment_date(self):
        dates = ("2026-12-31", None, "2026-12-30")
        events = self._events(*map(self._payout, dates))["events"]
        self.assertEqual([row["status"] for row in events], ["announced", "announced", "paid"])
        self.assertEqual(events[0]["gross_per_unit"], 0.59366387)
        self.assertEqual(events[0]["ex_date"], "2025-12-23")
        self.assertNotIn("source_ref", events[0])

    def _tax(self, event_type, asset_class="stock", payment_date="2026-06-01"):
        row = self._payout(payment_date, "1.00", event_type=event_type)
        event = self._events(row, asset_class=asset_class)["events"][0]
        return event["kind"], event["tax_status"], event["net_per_unit"]

    def test_tax_of_each_kind(self):
        self.assertEqual(self._tax("jcp"), ("jcp", "estimated", 0.825))
        self.assertEqual(self._tax("jcp", payment_date="2025-12-31"), ("jcp", "estimated", 0.85))
        self.assertEqual(self._tax("jcp", payment_date=None), ("jcp", "estimated", 0.825))
        self.assertEqual(self._tax("dividend"), ("dividend", "exempt", 1))
        self.assertEqual(self._tax("income", "fii"), ("fii_income", "exempt", 1))

    def test_payout_without_a_tax_rule_has_no_net_amount(self):
        for event_type, asset_class, kind in (
            ("dividend", "bdr", "dividend"),
            ("amortization", "fii", "other"),
            ("income", "etf", "other"),
            ("unspecified", "stock", "other"),
        ):
            self.assertEqual(self._tax(event_type, asset_class), (kind, "unknown", None))

    def test_summary_has_only_what_was_paid_in_twelve_months(self):
        rows = [
            self._payout("2026-12-31", "9"),
            self._payout("2026-12-30", "0.1"),
            self._payout("2026-01-02", "0.2"),
            self._payout("2025-12-30", "9"),
        ]
        body = self._events(*rows, query="?limit=1", bars=[_BAR | {"close": 10.0}])
        self.assertEqual((body["gross_per_unit_12m"], body["yield_12m_pct"]), (0.3, 3.0))
        self.assertEqual(len(body["events"]), 1)
        self.assertIsNone(self._events(*rows, bars=[])["yield_12m_pct"])

    def test_summary_uses_the_units_of_the_last_price(self):
        """R$ 1,60 por cota antes de cada uma virar oito são R$ 0,20 por cota de hoje."""
        rows = [
            self._payout("2026-06-01", "1.60") | {"record_date": "2026-01-21"},
            self._payout("2026-06-01", "0.10") | {"record_date": "2026-01-22"},
        ]
        splits = [
            {"ex_date": "2026-01-22", "ratio": "8.000000000000"},
            # Só muda a quantidade depois do último preço coletado.
            {"ex_date": "2026-12-30", "ratio": "2.000000000000"},
        ]
        bar = _BAR | {"close": 10.0, "trade_date": "2026-12-29"}
        body = self._events(*rows, bars=[bar], splits=splits)
        self.assertEqual((body["gross_per_unit_12m"], body["yield_12m_pct"]), (0.3, 3.0))
        self.assertEqual(body["events"][0]["gross_per_unit"], 1.6)  # como foi anunciado

    def test_many_assets_in_one_reading(self):
        repo = MagicMock()
        repo.list_for.return_value = [self._payout(None), self._payout(None, asset_id=2)]
        assets = [{"id": number, "asset_class": "stock"} for number in (1, 2, 3)]
        payouts = PayoutsService(repo).list_for(assets)
        self.assertEqual({asset: len(rows) for asset, rows in payouts.items()}, {1: 1, 2: 1, 3: 0})
        repo.list_for.assert_called_once()

    def test_crypto_has_no_payouts(self):
        client = self._client(symbols_with_tracking=[{"symbol": "BTCUSDT", "tracked": True}])
        body = client.get("/api/v1/assets/crypto/BTCUSDT/events").json()
        self.assertEqual((body["gross_per_unit_12m"], body["events"]), (0, []))

    def test_missing_table_is_503_only_on_the_affected_route(self):
        client = self._client(assets=[_ASSET], daily_bars=[_BAR], corporate_events=[])
        self.builders["corporate_events"].execute.side_effect = APIError(
            {"code": "PGRST205", "message": "Could not find the table"}
        )
        response = client.get("/api/v1/assets/b3/PETR4/events")
        self.assertEqual(response.status_code, 503)
        self.assertIn("ainda não estão disponíveis", response.json()["detail"])
        self.assertEqual(client.get("/api/v1/assets/b3/PETR4/bars").status_code, 200)

    def test_other_database_errors_are_not_hidden(self):
        client = self._client(assets=[_ASSET], corporate_events=[])
        self.builders["corporate_events"].execute.side_effect = APIError(
            {"code": "42501", "message": "permission denied"}
        )
        self.assertEqual(client.get("/api/v1/assets/b3/PETR4/events").status_code, 500)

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
