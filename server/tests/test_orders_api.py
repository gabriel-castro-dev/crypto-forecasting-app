"""Offline tests for the order routes: access, validation and the state without migration."""

from datetime import date
from unittest.mock import patch

from fastapi.testclient import TestClient
from postgrest.exceptions import APIError
from test_api import ApiTestBase

from app.services.orders_service import OrdersService
from app.services.portfolio_service import PossibleDuplicateError

_ID = "11111111-1111-1111-1111-111111111111"
_ORDER = {
    "idempotency_key": _ID,
    "executor": "simulated",
    "symbol": "ITUB4",
    "side": "buy",
    "quantity": "100",
}
_ROUTES = (
    ("POST", "/orders/preview"),
    ("POST", "/orders"),
    ("GET", "/orders"),
    ("GET", f"/orders/{_ID}"),
    ("POST", f"/orders/{_ID}/cancel"),
    ("POST", f"/orders/{_ID}/executed"),
    ("POST", f"/orders/{_ID}/not_executed"),
    ("GET", "/simulations"),
    ("PUT", "/simulations/b3"),
)


class OrdersApiTests(ApiTestBase):
    def _failing_client(self, code, message="erro"):
        client, supabase, builder = self._authed_client([])
        error = APIError({"code": code, "message": message, "details": "100 a 38,42"})
        builder.execute.side_effect = error
        supabase.rpc.return_value.execute.side_effect = error
        return client

    def test_every_route_requires_a_token(self):
        client = TestClient(self.app)
        for method, path in _ROUTES:
            self.assertEqual(client.request(method, f"/api/v1{path}").status_code, 401, path)

    def test_without_the_migration_only_these_routes_stop(self):
        client = self._failing_client("PGRST202")
        for path in ("/orders", f"/orders/{_ID}", "/simulations"):
            response = client.get(f"/api/v1{path}")
            self.assertEqual(response.status_code, 503, path)
            self.assertIn("ainda não estão disponíveis", response.json()["detail"])
        self.assertEqual(client.get("/health").status_code, 200)

    def test_refusal_of_the_database_is_explained(self):
        for code, message, status, text in (
            ("PT409", "order_limit", 409, "limite de ordens"),
            ("PT404", "order_not_found", 404, "Ordem não encontrada"),
            ("PT409", "motivo novo", 409, "Atualize a página"),
        ):
            response = self._failing_client(code, message).get("/api/v1/orders")
            self.assertEqual(response.status_code, status)
            self.assertIn(text, response.json()["detail"])

    def test_possible_duplicate_tells_the_date_to_use(self):
        client, _, _ = self._authed_client([])
        error = PossibleDuplicateError("Você já importou.", date(2026, 12, 21))
        with patch.object(OrdersService, "mark_executed", side_effect=error):
            response = client.post(
                f"/api/v1/orders/{_ID}/executed", json={"quantity": 100, "price": 38}
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json(),
            {
                "detail": "Você já importou.",
                "code": "possible_duplicate",
                "trade_date": "2026-12-21",
            },
        )

    def test_values_stay_out_of_the_log(self):
        client = self._failing_client("23514", "quantidade 100")
        with self.assertLogs("app.controllers.errors", level="ERROR") as logs:
            self.assertEqual(client.get("/api/v1/orders").status_code, 500)
        self.assertNotIn("100", " ".join(logs.output))

    def test_orders_are_validated(self):
        client, _, _ = self._authed_client([])
        limit = {"order_type": "limit", "limit_price": "38", "valid_until": "2027-01-08"}
        for wrong in (
            {"idempotency_key": "1"},
            {"executor": "binance"},
            {"executor": "prepared", "market": "crypto"},
            {"quantity": "0"},
            {"quantity": "NaN"},
            {"quantity": "0.123456789"},
            {"limit_price": "38"},
            {"order_type": "limit"},
            {"valid_until": "2027-01-08"},
            limit | {"limit_price": "-1"},
            {"executed_price": "0.01"},
            {"confirmed_at": "2020-01-01T00:00:00Z"},
        ):
            response = client.post("/api/v1/orders", json=_ORDER | wrong)
            self.assertEqual(response.status_code, 422, wrong)
        self.assertEqual(client.get("/api/v1/orders?state=comprada").status_code, 422)
