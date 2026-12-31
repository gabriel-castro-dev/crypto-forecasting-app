"""Offline tests for the portfolio routes: access, uploads and what reaches the logs."""

import json
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from postgrest.exceptions import APIError
from test_api import ApiTestBase

from app.controllers.deps import get_portfolio_service
from app.services.portfolio_service import PortfolioError

_ID = "11111111-1111-1111-1111-111111111111"
_ROUTES = (
    ("GET", ""),
    ("POST", ""),
    ("PATCH", f"/{_ID}"),
    ("GET", f"/{_ID}/summary"),
    ("GET", f"/{_ID}/wealth"),
    ("GET", f"/{_ID}/wealth/performance"),
    ("GET", f"/{_ID}/wealth/risk"),
    ("GET", f"/{_ID}/performance"),
    ("GET", f"/{_ID}/income"),
    ("GET", f"/{_ID}/risk"),
    ("GET", f"/{_ID}/sales-tax"),
    ("GET", f"/{_ID}/signals"),
    ("GET", f"/{_ID}/transactions"),
    ("POST", f"/{_ID}/transactions"),
    ("PUT", f"/{_ID}/transactions/{_ID}"),
    ("DELETE", f"/{_ID}/transactions/{_ID}"),
    ("POST", f"/{_ID}/imports/preview"),
    ("POST", f"/{_ID}/imports"),
    ("GET", f"/{_ID}/imports"),
    ("DELETE", f"/{_ID}/imports/{_ID}"),
    ("POST", f"/{_ID}/resolutions"),
    ("GET", f"/{_ID}/differences"),
    ("POST", f"/{_ID}/differences/WEGE3/adjust"),
    ("GET", f"/{_ID}/funds"),
    ("POST", f"/{_ID}/funds/movements"),
    ("DELETE", f"/{_ID}/funds/movements/{_ID}"),
    ("POST", f"/{_ID}/funds/identify"),
)
_PREVIEW = f"/api/v1/portfolios/{_ID}/imports/preview"


class PortfolioApiTests(ApiTestBase):
    def _failing_client(self, code, message="erro", details=None):
        client, _, builder = self._authed_client([])
        builder.execute.side_effect = APIError(
            {"code": code, "message": message, "details": details, "hint": None}
        )
        return client

    def test_every_route_requires_a_token(self):
        client = TestClient(self.app)
        for method, path in _ROUTES:
            response = client.request(method, f"/api/v1/portfolios{path}")
            self.assertEqual(response.status_code, 401, (method, path))

    def test_body_is_not_read_before_the_token_is_checked(self):
        def body():
            raise AssertionError("O corpo foi lido sem token")
            yield b""

        client = TestClient(self.app)
        headers = {"Content-Type": "multipart/form-data; boundary=x"}
        self.assertEqual(client.post(_PREVIEW, content=body(), headers=headers).status_code, 401)

    def test_total_size_is_counted_while_the_body_arrives(self):
        client, _, _ = self._authed_client([])
        sent = 0

        def body():
            nonlocal sent
            yield b'--x\r\nContent-Disposition: form-data; name="files"; filename="a.xlsx"\r\n\r\n'
            while sent < 40:
                sent += 1
                yield b"0" * 1024 * 1024

        headers = {"Content-Type": "multipart/form-data; boundary=x"}
        response = client.post(_PREVIEW, content=body(), headers=headers)
        self.assertEqual(response.status_code, 413)
        self.assertIn("15 MB", response.json()["detail"])

    def test_files_never_touch_the_disk(self):
        client, _, _ = self._authed_client([])
        big = b"0" * (4 * 1024 * 1024)
        with patch.object(tempfile, "TemporaryFile", side_effect=AssertionError("Gravou no disco")):
            response = client.post(_PREVIEW, files={"files": ("a.xlsx", big)})
        self.assertNotEqual(response.status_code, 500)

    def test_invalid_uploads(self):
        client, _, _ = self._authed_client([{"id": _ID}])
        file = ("a.xlsx", b"PK")
        for arguments in (
            {"json": {}},
            {"files": {"outro": file}},
            {"files": [("files", file)] * 11},
            {"files": {"files": file}, "data": {"resolutions": "x"}},
            {"files": {"files": file}, "data": {"fund_choices": '[{"cnpj": "1"}]'}},
            {"files": {"files": file}, "data": {"resolutions": '[{"source_symbol": "ELET3"}]'}},
        ):
            self.assertEqual(client.post(_PREVIEW, **arguments).status_code, 400, arguments)

    def test_refused_file_name_and_values_stay_out_of_the_log(self):
        client, _, _ = self._authed_client([])
        with self.assertNoLogs("app", level="INFO"):
            client.post(_PREVIEW, files={"files": ("cpf-12345678900.xlsx", b"PK")})

    def test_missing_tables_answer_503(self):
        for code in ("PGRST205", "PGRST202"):
            client = self._failing_client(code)
            for screen in (
                "",
                "/summary",
                "/wealth",
                "/wealth/performance",
                "/wealth/risk",
                "/sales-tax",
                "/funds",
            ):
                path = screen and f"/{_ID}{screen}"
                response = client.get(f"/api/v1/portfolios{path}")
                self.assertEqual(response.status_code, 503)

    def test_database_error_never_logs_the_values(self):
        client = self._failing_client(
            "23514",
            'new row violates check constraint for "123.456.789-00"',
            "Failing row contains (123.456.789-00, 1500.00).",
        )
        with self.assertLogs("app.controllers.errors", level="ERROR") as logs:
            response = client.get(f"/api/v1/portfolios/{_ID}/summary")
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("123.456", json.dumps(logs.output) + response.text)
        self.assertIn("23514", logs.output[0])
        self.assertIn("/{portfolio_id}/summary", logs.output[0])

    def test_sales_tax_of_someone_else_and_of_a_simulation(self):
        path = f"/api/v1/portfolios/{_ID}/sales-tax"
        # A RLS esconde a carteira de outra pessoa: a busca volta vazia.
        self.assertEqual(self._authed_client([])[0].get(path).status_code, 404)
        self.assertEqual(self._authed_client([])[0].get(f"{path}?year=1").status_code, 422)
        service = MagicMock()
        service.sales_tax.side_effect = PortfolioError("Só na carteira real.")
        client, _, _ = self._authed_client([])
        self.app.dependency_overrides[get_portfolio_service] = lambda: service
        response = client.get(path)
        self.assertEqual(
            (response.status_code, response.json()["detail"]), (409, "Só na carteira real.")
        )

    def test_wealth_is_validated_and_belongs_to_the_person(self):
        client, _, _ = self._authed_client([])
        path = f"/api/v1/portfolios/{_ID}/wealth"
        self.assertEqual(client.get(path).status_code, 404)
        for months in (0, 61):
            self.assertEqual(client.get(f"{path}?months={months}").status_code, 422)
        self.assertEqual(client.get(f"{path}/performance").status_code, 404)
        self.assertEqual(client.get(f"{path}/performance?period=5y").status_code, 422)

    def test_wealth_of_a_simulation_is_refused(self):
        rows = [{"id": _ID, "kind": "simulated", "name": "x"}]
        client, _, _ = self._authed_client(rows)
        with patch("app.services.portfolio_service.PortfolioService.reading") as reading:
            reading.return_value = MagicMock(is_simulated=True)
            for screen in ("performance", "risk"):
                path = f"/api/v1/portfolios/{_ID}/wealth/{screen}"
                self.assertEqual(client.get(path).status_code, 409)

    def test_storage_limit_is_explained(self):
        response = self._failing_client("PT409", "portfolio_limit").post(
            "/api/v1/portfolios", json={}
        )
        self.assertEqual(response.status_code, 409)
        self.assertIn("limite", response.json()["detail"])

    def test_portfolio_of_someone_else_does_not_exist(self):
        client, _, _ = self._authed_client([])
        response = client.get(f"/api/v1/portfolios/{_ID}/summary")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(client.get("/api/v1/portfolios/1/summary").status_code, 422)

    def test_the_site_may_send_every_method_it_uses(self):
        client = TestClient(self.app)
        for method, path in _ROUTES:
            headers = {
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": method,
            }
            response = client.options(f"/api/v1/portfolios{path}", headers=headers)
            self.assertEqual(response.status_code, 200, (method, path))

    def test_rename(self):
        path = f"/api/v1/portfolios/{_ID}"
        row = {
            "id": _ID,
            "name": "Aposentadoria",
            "kind": "real",
            "created_at": "2026-01-01T00:00:00Z",
        }
        client, _, builder = self._authed_client([row])
        response = client.patch(path, json={"name": "  Aposentadoria "})
        self.assertEqual((response.status_code, response.json()["name"]), (200, "Aposentadoria"))
        builder.update.assert_called_once_with({"name": "Aposentadoria"})

        for body in ({}, {"name": " "}, {"name": "x" * 61}, {"name": "x", "kind": "simulated"}):
            self.assertEqual(client.patch(path, json=body).status_code, 422, body)

        client, _, _ = self._authed_client([])
        self.assertEqual(client.patch(path, json={"name": "x"}).status_code, 404)
        response = self._failing_client("23505").patch(path, json={"name": "x"})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"], "Você já tem uma carteira com este nome.")

    def test_entries_are_validated(self):
        client, _, _ = self._authed_client([])
        valid = {"symbol": "WEGE3", "kind": "buy", "quantity": "10", "price": "45.80"}
        for wrong in (
            {"quantity": "0"},
            {"quantity": "-1"},
            {"quantity": "NaN"},
            {"quantity": "1e30"},
            {"price": None},
            {"price": "-1"},
            {"kind": "dividend"},
            {"symbol": 'x",a'},
            {"user_id": "outra"},
            {"trade_date": "1900-01-01"},
        ):
            response = client.post(f"/api/v1/portfolios/{_ID}/transactions", json=valid | wrong)
            self.assertEqual(response.status_code, 422, wrong)


class DeletedAccountTokenTests(unittest.TestCase):
    def test_token_of_a_deleted_account_is_refused(self):
        from app.auth.verifier import TokenError, TokenVerifier

        verifier = TokenVerifier(MagicMock(SUPABASE_URL="https://x.supabase.co"))
        payload = {"sub": "a", "role": "authenticated"}
        with (
            patch("app.auth.verifier.jwt.get_unverified_header", return_value={"alg": "ES256"}),
            patch("app.auth.verifier.jwt.decode", return_value=payload),
            patch.object(verifier, "_jwks"),
        ):
            self.assertEqual(verifier.verify("t").sub, "a")
            verifier.forget("a")
            with self.assertRaises(TokenError):
                verifier.verify("t")


class PortfolioIncomeTests(ApiTestBase):
    """The announced payouts of the assets reach the portfolio, multiplied by the position."""

    _ASSET = {"id": 1, "market": "b3", "symbol": "WEGE3", "name": "Weg", "asset_class": "stock"}

    def _income(self, payouts):
        tables = {
            "portfolios": [{"id": _ID}],
            "portfolio_transactions": [
                {
                    "id": "t1",
                    "asset_id": 1,
                    "source_symbol": "WEGE3",
                    "kind": "buy",
                    "trade_date": "2026-01-05",
                    "quantity": "100",
                    "price": "40",
                    "costs": "0",
                    "amount": None,
                    "source": "manual",
                    "fingerprint": None,
                    "matched_fingerprint": None,
                    "import_batch_id": None,
                    "created_at": "2026-01-05T12:00:00+00:00",
                }
            ],
            "import_batches": [],
            "assets": [self._ASSET],
            "corporate_events": payouts,
        }
        client, supabase, _ = self._authed_client([])
        builders = {name: MagicMock() for name in tables}
        for name, builder in builders.items():
            for method in ("select", "eq", "in_", "order", "limit", "range"):
                getattr(builder, method).return_value = builder
            if isinstance(tables[name], Exception):
                builder.execute.side_effect = tables[name]
            else:
                builder.execute.return_value.data = tables[name]
        supabase.table.side_effect = builders.__getitem__
        return client.get(f"/api/v1/portfolios/{_ID}/income")

    def _payout(self, event_type, record_date, payment_date):
        return {
            "id": 1,
            "asset_id": 1,
            "event_type": event_type,
            "amount": "0.400000000000",
            "record_date": record_date,
            "ex_date": None,
            "payment_date": payment_date,
            "approved_on": None,
            "source": "b3",
            "source_ref": None,
        }

    def test_announced_payouts_are_multiplied_by_the_position_and_taxed(self):
        response = self._income(
            [
                self._payout("jcp", "2026-06-01", "2999-01-01"),
                self._payout("unspecified", "2026-06-02", None),
                self._payout("dividend", "2026-03-02", "2026-03-20"),
                self._payout("dividend", "2025-12-01", "2026-02-20"),  # antes da compra
            ]
        )
        body = response.json()
        self.assertEqual(response.status_code, 200, body)
        self.assertTrue(body["has_announcements"])
        self.assertEqual(
            [(i["kind"], i["gross_amount"], i["net_amount"]) for i in body["upcoming"]],
            [("jcp", 40, 33), ("other", 40, None)],
        )
        self.assertEqual(
            [(i["kind"], i["net_amount"], i["tax_status"]) for i in body["received"]],
            [("dividend", 40, "exempt")],
        )

    def test_before_the_migration_only_the_file_counts(self):
        missing = APIError({"code": "PGRST205", "message": "Could not find the table"})
        response = self._income(missing)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["has_announcements"])


if __name__ == "__main__":
    unittest.main()
