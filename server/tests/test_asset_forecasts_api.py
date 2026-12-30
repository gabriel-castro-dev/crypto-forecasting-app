"""Offline tests for the forecast, signals and scorecard endpoints."""

from unittest.mock import MagicMock

from postgrest.exceptions import APIError
from test_api import ApiTestBase

from app.services.asset_forecasts import AssetForecasts

_ASSET = {
    "id": 1,
    "market": "b3",
    "symbol": "PETR4",
    "name": "Petrobras",
    "asset_class": "stock",
    "currency": "BRL",
    "forecast_enabled": True,
}

_NEWEST = [{"origin_date": "2026-12-28"}]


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
            for method in ("select", "eq", "in_", "order", "range", "limit"):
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
        rows = [_forecast(), _forecast(horizon_sessions=21)]
        body = self._client([_NEWEST, rows]).get("/api/v1/assets/b3/petr4/forecast").json()
        self.assertEqual([item["horizon_sessions"] for item in body], [5, 21])
        first = body[0]
        self.assertAlmostEqual(first["lower"], 38.049, places=3)
        self.assertEqual(first["median"], 40.0)
        self.assertAlmostEqual(first["upper"], 42.051, places=3)
        self.assertEqual((first["reference_price"], first["reference_date"]), (40.0, "2026-12-28"))
        self.assertTrue(first["is_fallback"])
        self.assertEqual(first["volatility_level"], "high")
        self.assertIsNone(first["relative_percentile"])

    def test_asset_without_forecast_is_404(self):
        response = self._client([[]]).get("/api/v1/assets/b3/PETR4/forecast")
        self.assertEqual(response.status_code, 404)

    def test_signals_bring_the_numbers_of_the_reason(self):
        ended = _forecast(
            origin_date="2026-12-18",
            target_date="2026-12-28",
            outcome={"in_range": False, "realized_return": -0.10},
        )
        strong = _forecast(relative_percentile=90, relative_model="ridge")
        client = self._client([_NEWEST, [strong, _forecast(horizon_sessions=21)], [ended]])
        signals = client.get("/api/v1/assets/b3/PETR4/signals").json()
        self.assertEqual(
            [signal["kind"] for signal in signals],
            ["below_range", "stronger_than_ibovespa", "risk_up"],
        )
        self.assertAlmostEqual(signals[0]["reason_values"]["price"], 36.193, places=3)
        self.assertEqual(signals[0]["date"], "2026-12-28")
        self.assertEqual(
            signals[2]["reason_values"], {"volatility": 0.45, "usual_volatility": 0.30}
        )

    def test_ordinary_day_has_no_signal(self):
        quiet = _forecast(horizon_sessions=21, volatility=0.31)
        inside = _forecast(outcome={"in_range": True, "realized_return": 0.01})
        waiting = _forecast(outcome=None)
        client = self._client([_NEWEST, [quiet], [inside, waiting]])
        self.assertEqual(client.get("/api/v1/assets/b3/PETR4/signals").json(), [])

    def test_several_assets_are_read_at_once(self):
        rows = [
            _forecast(horizon_sessions=21),
            _forecast(horizon_sessions=21, asset_id=2, volatility=0.1),
        ]
        repo = MagicMock(latest=lambda ids: rows, ended_on=lambda ids, day: [])
        service = AssetForecasts(repo)
        self.assertEqual(set(service.latest([1, 2, 3])), {1, 2})
        self.assertEqual(
            {asset: found[0].kind for asset, found in service.signals([1, 2, 3]).items()},
            {1: "risk_up", 2: "risk_down"},
        )

    def test_scorecard_adds_the_horizons_and_lists_the_latest(self):
        row = {
            "market": "b3",
            "horizon_sessions": 5,
            "total": 1000,
            "hits": 780,
            "historical": 1000,
            "sessions": 7,
            "first_origin": "2026-12-28",
            "last_target": "2027-01-14",
        }
        later = {**row, "horizon_sessions": 21, "sessions": 20, "last_target": "2027-02-14"}
        ended = _forecast(
            outcome={"in_range": True, "realized_return": 0.0}, asset={"symbol": "PETR4"}
        )
        client = self._client([[ended]], scorecard=[row, later])
        body = client.get("/api/v1/forecasts/scorecard").json()
        self.assertEqual((body["hits"], body["total"], body["expected_rate"]), (1560, 2000, 0.8))
        self.assertEqual((body["from"], body["to"]), ("2026-12-28", "2027-02-14"))
        self.assertEqual([line["is_conclusive"] for line in body["horizons"]], [False, True])
        self.assertEqual(body["latest"][0]["final_price"], 40.0)

    def test_scorecard_is_empty_before_the_first_forecast_ends(self):
        body = self._client([[]]).get("/api/v1/forecasts/scorecard").json()
        self.assertEqual((body["total"], body["from"], body["latest"]), (0, None, []))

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
