"""Offline tests for the export and the deletion of an account."""

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from postgrest.exceptions import APIError
from test_api import _CLAIMS, ApiTestBase

from app.services.account_service import AccountService


class AccountApiTests(ApiTestBase):
    def setUp(self):
        from app.controllers import account
        from app.controllers.deps import get_account_service

        self.calls = MagicMock()
        self.calls.portfolios.export.return_value = {"portfolios": [], "portfolio_transactions": []}
        self.calls.preferences.get.return_value = {"theme": "dark"}
        self.calls.orders.export.return_value = {"orders": []}
        self.calls.fixed_income.export.return_value = {"fixed_income_papers": []}
        self.calls.funds.export.return_value = {"fund_movements": [], "fund_balances": []}
        self.calls.notifications.export.return_value = {"notification_reads": []}
        service = AccountService(
            self.calls.portfolios,
            self.calls.preferences,
            self.calls.identity,
            self.calls.orders,
            self.calls.fixed_income,
            self.calls.funds,
            self.calls.notifications,
        )
        self.client, _, _ = self._authed_client([])
        self.app.dependency_overrides[get_account_service] = lambda: service
        self.verifier = patch.object(account, "get_verifier").start()()
        self.addCleanup(patch.stopall)

    def test_routes_require_a_token(self):
        self.app.dependency_overrides.clear()
        client = TestClient(self.app)
        self.assertEqual(client.get("/api/v1/account").status_code, 401)
        self.assertEqual(client.get("/api/v1/account/export").status_code, 401)
        self.assertEqual(client.delete("/api/v1/account").status_code, 401)

    def test_supabase_is_the_last_one_deleted(self):
        self.assertEqual(self.client.delete("/api/v1/account").status_code, 204)
        steps = [call[0] for call in self.calls.mock_calls]
        self.assertEqual(
            steps,
            [
                "portfolios.list_portfolios",
                "preferences.delete",
                "identity.delete_user",
                "portfolios.delete_account",
            ],
        )
        self.calls.preferences.delete.assert_called_once_with(_CLAIMS.sub)
        self.verifier.forget.assert_called_once_with(_CLAIMS.sub)

    def test_a_failure_halfway_can_be_repeated(self):
        for step in (
            self.calls.preferences.delete,
            self.calls.identity.delete_user,
            self.calls.portfolios.delete_account,
        ):
            step.side_effect = RuntimeError("fora do ar")
            response = self.client.delete("/api/v1/account")
            self.assertEqual(response.status_code, 503)
            self.assertIn("Tente de novo", response.json()["detail"])
            self.verifier.forget.assert_not_called()
            step.side_effect = None
        self.assertEqual(self.client.delete("/api/v1/account").status_code, 204)

    def test_without_the_migration_nothing_is_deleted(self):
        self.calls.portfolios.list_portfolios.side_effect = APIError({"code": "PGRST205"})
        self.assertEqual(self.client.delete("/api/v1/account").status_code, 503)
        self.calls.preferences.delete.assert_not_called()

    def test_export_brings_everything_as_a_download(self):
        response = self.client.get("/api/v1/account/export")
        self.assertIn("attachment", response.headers["content-disposition"])
        self.assertEqual(response.headers["cache-control"], "no-store")
        body = response.json()
        self.assertEqual(body["account"]["id"], _CLAIMS.sub)
        self.assertEqual(body["preferences"], {"theme": "dark"})
        self.assertIn("portfolio_transactions", body)
        self.assertIn("orders", body)
        self.assertIn("fixed_income_papers", body)
        self.assertIn("fund_movements", body)
        self.assertIn("fund_balances", body)
        self.assertIn("notification_reads", body)

    def test_the_account_works_without_the_funds_migration(self):
        self.calls.portfolios.list_portfolios.return_value = []
        self.calls.portfolios.count_transactions.return_value = 0
        self.calls.orders.count.return_value = 0
        self.calls.funds.count.return_value = 4
        self.assertEqual(self.client.get("/api/v1/account").json()["fund_movements_count"], 4)
        self.calls.funds.count.side_effect = APIError({"code": "PGRST205"})
        self.calls.funds.export.side_effect = APIError({"code": "PGRST205"})
        self.assertEqual(self.client.get("/api/v1/account").json()["fund_movements_count"], 0)
        self.assertNotIn("fund_movements", self.client.get("/api/v1/account/export").json())

    def test_the_account_works_without_the_orders_migration(self):
        missing = APIError({"code": "PGRST205"})
        self.calls.portfolios.list_portfolios.return_value = []
        self.calls.portfolios.count_transactions.return_value = 3
        self.calls.funds.count.return_value = 0
        self.calls.orders.count.return_value = 2
        self.assertEqual(self.client.get("/api/v1/account").json()["orders_count"], 2)
        self.calls.orders.count.side_effect = self.calls.orders.export.side_effect = missing
        self.assertEqual(self.client.get("/api/v1/account").json()["orders_count"], 0)
        self.assertNotIn("orders", self.client.get("/api/v1/account/export").json())
