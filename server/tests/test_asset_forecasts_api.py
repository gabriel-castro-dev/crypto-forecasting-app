"""Offline tests for the forecast, signals and scorecard endpoints."""

from unittest.mock import MagicMock

from postgrest.exceptions import APIError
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


def _forecast(**changes) -> dict:
    return {
        "asset_id": 1,
        "origin_date": "2026-12-28",
        "horizon_sessions": 5,
        "target_date": "2027-01-06",
        "origin_close": 40.0,
        "return_q10": -0.05,
        "return_q50": 0.0,
        "return_q90": 0.05,
        "range_model": "historical",
        "range_is_fallback": True,
        "volatility": 0.45,
        "usual_volatility": 0.30,
        "volatility_percentile": 80,
        "volatility_model": "ewma",
        "volatility_is_fallback": True,
        "relative_percentile": None,
        "relative_model": None,
        "model_version": "b3-20261228-abc1234",
        **changes,
    }


class AssetForecastEndpointTests(ApiTestBase):
    def _client(self, forecasts=(), scorecard=(), error=None):
        """``forecasts`` answers each query of ``asset_forecasts`` in turn."""
        client, supabase, _ = self._authed_client([])

        def table(rows_by_call):
            builder = MagicMock()
            for method in ("select", "eq", "order", "limit"):
                getattr(builder, method).return_value = builder
            builder.execute.side_effect = error or [MagicMock(data=rows) for rows in rows_by_call]
            return builder

        assets = MagicMock()
        for method in ("select", "eq", "limit"):
            getattr(assets, method).return_value = assets
        assets.execute.return_value.data = [_ASSET]
        tables = {
            "assets": assets,
            "asset_forecasts": table(forecasts),
            "asset_forecast_scorecard": table([list(scorecard)]),
        }
        supabase.table.side_effect = tables.__getitem__
        return client

    def test_routes_require_a_token(self):
        from fastapi.testclient import TestClient

        client = TestClient(self.app)
        for path in (
            "/assets/b3/PETR4/forecast",
            "/assets/b3/PETR4/signals",
            "/forecasts/scorecard",
        ):
            self.assertEqual(client.get(f"/api/v1{path}").status_code, 401, path)

    def test_forecast_brings_the_range_in_price_and_says_it_is_historical(self):
        rows = [_forecast(), _forecast(origin_date="2026-12-23", horizon_sessions=21)]
        body = self._client([rows]).get("/api/v1/assets/b3/petr4/forecast").json()
        self.assertEqual(len(body["horizons"]), 1)  # só a origem mais recente
        horizon = body["horizons"][0]
        self.assertAlmostEqual(horizon["range"]["low"], 38.049, places=3)
        self.assertAlmostEqual(horizon["range"]["high"], 42.051, places=3)
        self.assertTrue(horizon["range"]["is_fallback"])
        self.assertEqual(horizon["volatility"]["level"], "high")
        self.assertIsNone(horizon["relative_strength"])

    def test_asset_without_forecast_is_404(self):
        response = self._client([[]]).get("/api/v1/assets/b3/PETR4/forecast")
        self.assertEqual(response.status_code, 404)

    def test_signals_explain_themselves_without_advice(self):
        ended = _forecast(
            origin_date="2026-12-18",
            target_date="2026-12-28",
            outcome={"in_range": False, "realized_return": -0.10},
        )
        strong = _forecast(relative_percentile=90, relative_model="ridge")
        signals = self._client([[strong], [ended]]).get("/api/v1/assets/b3/PETR4/signals").json()
        self.assertEqual(
            [signal["kind"] for signal in signals],
            ["below_range", "stronger_than_ibovespa", "risk_up"],
        )
        self.assertIn("-9,5%", signals[0]["reason"])
        text = " ".join(signal["reason"].lower() for signal in signals)
        for word in ("compre", "venda", "oportunidade", "garantido"):
            self.assertNotIn(word, text)

    def test_ordinary_day_has_no_signal(self):
        quiet = _forecast(volatility=0.31)
        inside = _forecast(outcome={"in_range": True, "realized_return": 0.01})
        waiting = _forecast(outcome=None)
        client = self._client([[quiet], [inside, waiting]])
        self.assertEqual(client.get("/api/v1/assets/b3/PETR4/signals").json(), [])

    def test_scorecard_hides_the_rate_while_there_are_few_sessions(self):
        row = {
            "market": "b3",
            "horizon_sessions": 5,
            "range_is_fallback": True,
            "evaluated": 1000,
            "hits": 780,
            "origin_dates": 7,
            "first_origin": "2026-12-28",
            "last_origin": "2027-01-06",
        }
        later = {**row, "horizon_sessions": 21, "origin_dates": 20}
        body = self._client(scorecard=[row, later]).get("/api/v1/forecasts/scorecard").json()
        self.assertEqual([line["hit_rate"] for line in body], [None, 0.78])
        self.assertEqual((body[0]["hits"], body[0]["expected_rate"]), (780, 0.8))

    def test_missing_tables_answer_503_only_here(self):
        missing = APIError(
            {"code": "PGRST205", "message": "not found", "hint": None, "details": None}
        )
        client = self._client(error=missing)
        for path in (
            "/assets/b3/PETR4/forecast",
            "/assets/b3/PETR4/signals",
            "/forecasts/scorecard",
        ):
            response = client.get(f"/api/v1{path}")
            self.assertEqual(response.status_code, 503, path)
            self.assertIn("not available yet", response.json()["detail"])
