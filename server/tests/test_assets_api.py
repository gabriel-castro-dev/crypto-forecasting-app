"""Offline tests for the asset and benchmark endpoints."""

import unittest
from datetime import date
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

    def _events(self, *rows, query="", bars=(_BAR,), asset_class="stock"):
        client = self._client(
            assets=[_ASSET | {"asset_class": asset_class}],
            corporate_events=list(rows),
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
        with self.assertRaises(APIError):
            client.get("/api/v1/assets/b3/PETR4/events")

    def test_benchmark_values(self):
        row = {"code": "CDI", "date": "2026-12-28", "value": 0.050788, "source": "bcb"}
        client = self._client(benchmark_values=[row])
        self.assertEqual(client.get("/api/v1/benchmarks/CDI").json()[0]["value"], 0.050788)
        self.assertEqual(client.get("/api/v1/benchmarks/SELIC").status_code, 422)


if __name__ == "__main__":
    unittest.main()
