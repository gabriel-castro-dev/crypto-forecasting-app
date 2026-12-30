"""Offline tests for the routes of the bell."""

import unittest

from fastapi.testclient import TestClient
from postgrest.exceptions import APIError
from test_api import ApiTestBase

_PATH = "/api/v1/notifications"
_KEY = "material_fact:" + "a" * 24


class NotificationsApiTests(ApiTestBase):
    def test_routes_require_a_token(self):
        client = TestClient(self.app)
        self.assertEqual(client.get(_PATH).status_code, 401)
        self.assertEqual(client.post(f"{_PATH}/read", json={"keys": [_KEY]}).status_code, 401)

    def test_before_the_migration_both_answer_503(self):
        client, supabase, builder = self._authed_client([])
        builder.upsert.return_value = builder
        builder.execute.side_effect = APIError({"code": "PGRST205", "message": "x"})
        self.assertEqual(client.get(_PATH).status_code, 503)
        response = client.post(f"{_PATH}/read", json={"keys": [_KEY]})
        self.assertEqual(response.status_code, 503)
        self.assertIn("ainda não", response.json()["detail"])

    def test_keys_are_validated(self):
        client, supabase, builder = self._authed_client([])
        for body in (
            {},
            {"keys": []},
            {"keys": ["PETR4"]},
            {"keys": ["material_fact:" + "a" * 121]},
            {"keys": [_KEY] * 51},
            {"keys": [_KEY], "user_id": "outra"},
        ):
            self.assertEqual(client.post(f"{_PATH}/read", json=body).status_code, 422, body)
        supabase.table.assert_not_called()

    def test_marking_twice_sends_each_key_once(self):
        client, _, builder = self._authed_client([])
        builder.upsert.return_value = builder
        rule = "rule_change:2027-01-regra@2026-12-31"
        response = client.post(f"{_PATH}/read", json={"keys": [_KEY, rule, _KEY]})
        self.assertEqual(response.status_code, 204)
        self.assertEqual(builder.upsert.call_args.args[0], [{"key": _KEY}, {"key": rule}])


if __name__ == "__main__":
    unittest.main()
