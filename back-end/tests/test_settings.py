"""Settings: variáveis só são exigidas por quem conecta de fato (AGENTS.md)."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import Settings, get_settings

_SUPABASE_ONLY = {"SUPABASE_URL": "https://test-project.supabase.co", "SUPABASE_KEY": "service"}


class SettingsTests(unittest.TestCase):
    def tearDown(self):
        get_settings.cache_clear()

    def test_supabase_only_job_loads_without_binance_keys(self):
        with patch.dict(os.environ, _SUPABASE_ONLY, clear=True):
            settings = Settings(_env_file=None)
        self.assertIsNone(settings.BINANCE_API_KEY)
        self.assertIsNone(settings.BINANCE_API_SECRET)

    def test_binance_client_fails_clearly_without_keys(self):
        from app.clients.binance_client import BinanceClient

        with patch.dict(os.environ, _SUPABASE_ONLY, clear=True):
            get_settings.cache_clear()
            with patch("config.Settings.model_config", {"env_file": None}):
                with self.assertRaisesRegex(RuntimeError, "BINANCE_API_KEY"):
                    BinanceClient()


class ServiceRoleKeyTests(unittest.TestCase):
    """A service_role só existe nos jobs: a API sobe e funciona sem ela."""

    _API_ONLY = {
        "SUPABASE_URL": "https://test-project.supabase.co",
        "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test",
    }

    def setUp(self):
        get_settings.cache_clear()
        self.addCleanup(get_settings.cache_clear)
        for patcher in (
            patch.dict(os.environ, self._API_ONLY, clear=True),
            patch("config.Settings.model_config", {"env_file": None}),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_api_starts_without_the_service_role_key(self):
        from fastapi.testclient import TestClient

        with patch.dict(os.environ, self._API_ONLY):
            from app.main import create_app

            response = TestClient(create_app()).get("/health")
        self.assertEqual(response.status_code, 200)

    def test_repository_without_injected_client_fails_instead_of_bypassing_rls(self):
        from app.repositories.klines_repository import KlinesRepository

        with self.assertRaisesRegex(RuntimeError, "SUPABASE_KEY"):
            KlinesRepository()


if __name__ == "__main__":
    unittest.main()
