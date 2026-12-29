"""Settings: variáveis só são exigidas por quem conecta de fato (AGENTS.md)."""

import os
import sys
import tempfile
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

    def test_env_file_shared_with_the_web_project_is_accepted(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {}, clear=True):
            env_file = Path(folder) / ".env"
            env_file.write_text(
                "SUPABASE_URL=https://test-project.supabase.co\n"
                "NUXT_PUBLIC_API_BASE=http://localhost:8000\n",
                encoding="utf-8",
            )
            settings = Settings(_env_file=env_file)
        self.assertEqual(settings.SUPABASE_URL, "https://test-project.supabase.co")

    def test_env_file_lives_at_the_repository_root(self):
        root = Path(__file__).resolve().parents[2]
        self.assertEqual(Settings.model_config["env_file"], root / ".env")

    def _binance_client(self, **env):
        from app.clients import binance_client

        with (
            patch.dict(os.environ, {**_SUPABASE_ONLY, **env}, clear=True),
            patch("config.Settings.model_config", {"env_file": None}),
            patch.object(binance_client.Client, "ping", autospec=True) as ping,
        ):
            get_settings.cache_clear()
            client = binance_client.BinanceClient()
        # O ping que valida a conexão já precisa ir para o host definitivo.
        ping.assert_called_once_with(client.client)
        return client.client

    def test_binance_client_reads_public_market_data_without_keys(self):
        client = self._binance_client()
        self.assertEqual(
            client._create_api_uri("klines"), "https://data-api.binance.vision/api/v3/klines"
        )
        self.assertIsNone(client.API_KEY)

    def test_testnet_keeps_its_own_host(self):
        client = self._binance_client(USE_TESTNET="true")
        self.assertIn("testnet.binance.vision", client._create_api_uri("klines"))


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
