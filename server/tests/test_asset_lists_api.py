"""Offline tests for the Discover lists (GET /assets/lists)."""

import unittest

from postgrest.exceptions import APIError
from test_api import ApiTestBase


def _row(symbol, change, volume, **extra):
    return {
        "market": "b3",
        "symbol": symbol,
        "name": f"Empresa {symbol}",
        "asset_class": "stock",
        "trade_date": "2026-12-29",
        "close": 10.0,
        "change_pct": change,
        "financial_volume": volume,
        "volatility_pct": 30.0,
        **extra,
    }


class AssetListsTests(ApiTestBase):
    def _get(self, rows, query=""):
        client, self.supabase, self.builder = self._authed_client([])
        self.builder.range.return_value = self.builder
        self.builder.execute.return_value.data = rows
        return client.get(f"/api/v1/assets/lists{query}")

    def _symbols(self, rows, query):
        return [item["symbol"] for item in self._get(rows, query).json()["items"]]

    def test_requires_a_token(self):
        from fastapi.testclient import TestClient

        self.assertEqual(TestClient(self.app).get("/api/v1/assets/lists").status_code, 401)

    def test_most_traded_is_the_default_and_brings_every_field(self):
        body = self._get([_row("AAAA3", 1.0, 2e6), _row("BBBB4", -1.0, 9e6)]).json()
        self.assertEqual(body["total"], 2)
        self.assertEqual([item["symbol"] for item in body["items"]], ["BBBB4", "AAAA3"])
        self.assertEqual(
            body["items"][1],
            {
                "market": "b3",
                "symbol": "AAAA3",
                "name": "Empresa AAAA3",
                "asset_class": "stock",
                "close": 10.0,
                "change_pct": 1.0,
                "financial_volume": 2e6,
                "volatility_level": "medium",
                "trade_date": "2026-12-29",
            },
        )
        self.builder.eq.assert_called_with("market", "b3")

    def test_gainers_and_losers_leave_out_thin_trading_and_the_wrong_direction(self):
        rows = [
            _row("SOBE3", 2.0, 2e6),
            _row("MAIS3", 5.0, 2e6),
            _row("POUCO3", 40.0, 1e6),  # precisa passar de 1 milhão
            _row("ZERO3", 0.0, 2e6),
            _row("NOVO3", None, 2e6),  # só um pregão: sem variação
            _row("CAI3", -3.0, 2e6),
            _row("CAIU3", -7.0, 2e6),
        ]
        self.assertEqual(self._symbols(rows, "?list=gainers"), ["MAIS3", "SOBE3"])
        self.assertEqual(self._symbols(rows, "?list=losers"), ["CAIU3", "CAI3"])

    def test_asset_that_stopped_trading_is_left_out(self):
        rows = [
            _row("AAAA3", 1.0, 2e6),
            _row("BBBB3", 1.0, 3e6),
            _row("PAROU3", 9.0, 9e6, trade_date="2026-11-03"),
        ]
        self.assertEqual(self._symbols(rows, ""), ["BBBB3", "AAAA3"])

    def test_half_finished_collection_does_not_empty_the_list(self):
        rows = [
            _row("AAAA3", 1.0, 2e6, trade_date="2026-12-28"),
            _row("BBBB3", 1.0, 3e6, trade_date="2026-12-28"),
            _row("CCCC3", 1.0, 4e6),
        ]
        self.assertEqual(self._symbols(rows, ""), ["CCCC3", "BBBB3", "AAAA3"])

    def test_pages_keep_the_total(self):
        rows = [_row(f"A{i:02}", 1.0, 1e9 - i) for i in range(45)]
        body = self._get(rows, "?limit=20&offset=40").json()
        self.assertEqual((body["total"], len(body["items"])), (45, 5))
        self.assertEqual(body["items"][0]["symbol"], "A40")
        beyond = self._get(rows, "?offset=60").json()
        self.assertEqual((beyond["total"], beyond["items"]), (45, []))

    def test_filters_by_class(self):
        rows = [_row("AAAA3", 1.0, 2e6), _row("FUND11", 1.0, 2e6, asset_class="fii")]
        self.assertEqual(self._symbols(rows, "?class=fii"), ["FUND11"])

    def test_volatility_levels_follow_the_help_text(self):
        """Design.md §10: baixa, menos de 25%; média, até 40%; alta, até 60%."""
        cases = [(24.99, "low"), (25, "medium"), (40, "medium"), (60, "high"), (60.1, "very_high")]
        for pct, level in [*cases, (None, None)]:
            with self.subTest(pct=pct):
                body = self._get([_row("AAAA3", 1.0, 2e6, volatility_pct=pct)]).json()
                self.assertEqual(body["items"][0]["volatility_level"], level)

    def test_market_without_data_is_an_empty_list(self):
        self.assertEqual(self._get([], "?market=crypto").json(), {"total": 0, "items": []})

    def test_invalid_parameters_are_422(self):
        for query in ("?list=buy_now", "?market=nyse", "?limit=0", "?limit=101", "?offset=-1"):
            self.assertEqual(self._get([], query).status_code, 422, query)

    def test_missing_view_is_503_only_here(self):
        client, supabase, builder = self._authed_client([])
        builder.range.return_value = builder
        builder.execute.side_effect = APIError({"code": "PGRST205", "message": "no table"})
        response = client.get("/api/v1/assets/lists")
        self.assertEqual(response.status_code, 503)
        self.assertIn("não estão disponíveis", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
