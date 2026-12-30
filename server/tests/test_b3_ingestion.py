"""Offline tests for the B3 jobs, with in-memory sources and repositories."""

import sys
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from postgrest.exceptions import APIError

from app.ingestion import b3_universe
from app.ingestion.b3_daily import BarsReport, ingest_bars, ingest_benchmark
from app.ingestion.b3_universe import refresh_universe, select_universe
from app.ingestion.simulated_orders import SettlementReport
from app.market_data.calendar import HISTORY_START, closed_sessions
from app.market_data.models import (
    AssetClass,
    Benchmark,
    BenchmarkPoint,
    DailyBar,
    ListedAsset,
    MarketDataError,
)
from app.repositories.assets_repository import AssetsRepository
from app.repositories.daily_bars_repository import DailyBarsRepository

_NOW = datetime(2026, 12, 28, 22, 0, tzinfo=timezone.utc)
_SESSIONS = closed_sessions(_NOW)


def _bars(factor=1.0, sessions=None):
    """Forty recent sessions; ``factor`` rewrites the adjusted price like a payout."""
    return [
        DailyBar(day, 10.0, 10.0, 10.0, 10.0, 10.0 * factor, 100)
        for day in (sessions or _SESSIONS[-40:])
    ]


class FakeSource:
    source = "fake"

    def __init__(self, by_symbol):
        self.by_symbol = by_symbol
        self.starts = []

    def fetch_bars(self, symbol, start):
        self.starts.append((symbol, start))
        answer = self.by_symbol[symbol]
        if isinstance(answer, Exception):
            raise answer
        return [bar for bar in answer if bar.trade_date >= start]


class FakeBars:
    def __init__(self):
        self.rows = {}

    def closes_since(self, start):
        return {
            asset_id: {d: (b.close, b.adj_close) for d, b in bars.items() if d >= start}
            for asset_id, bars in self.rows.items()
        }

    def upsert(self, asset_id, bars, source):
        self.rows.setdefault(asset_id, {}).update({bar.trade_date: bar for bar in bars})
        return len(bars)


class IngestBarsTests(unittest.TestCase):
    def _run(self, source, repo):
        assets = MagicMock()
        assets.list_active.return_value = [
            {"id": number, "symbol": symbol} for number, symbol in enumerate(source.by_symbol, 1)
        ]
        return ingest_bars(source, assets, repo, _NOW, pause=0)

    def test_first_run_loads_history_and_second_changes_nothing(self):
        repo, source = FakeBars(), FakeSource({"PETR4": _bars()})
        first = self._run(source, repo)
        before = dict(repo.rows[1])
        second = self._run(source, repo)
        self.assertEqual(first.reloaded, ["PETR4"])
        self.assertEqual(second.reloaded, [])
        self.assertEqual(repo.rows[1], before)
        self.assertEqual(source.starts[0], ("PETR4", HISTORY_START))
        self.assertGreater(source.starts[1][1], HISTORY_START)

    def test_payout_reloads_the_whole_history(self):
        repo = FakeBars()
        self._run(FakeSource({"PETR4": _bars()}), repo)
        report = self._run(FakeSource({"PETR4": _bars(factor=0.98)}), repo)
        self.assertEqual(report.reloaded, ["PETR4"])
        self.assertEqual({bar.adj_close for bar in repo.rows[1].values()}, {9.8})

    def test_one_failure_does_not_stop_the_others_but_is_reported(self):
        source = FakeSource({"AAAA3": MarketDataError("HTTP 404"), "PETR4": _bars()})
        repo = FakeBars()
        report = self._run(source, repo)
        self.assertEqual(report.failed, ["AAAA3: MarketDataError"])
        self.assertEqual(len(repo.rows[2]), 40)
        self.assertFalse(report.is_acceptable)

    def test_asset_without_the_last_session_is_stale(self):
        report = self._run(FakeSource({"PETR4": _bars(sessions=_SESSIONS[-10:-1])}), FakeBars())
        self.assertEqual(report.stale, ["PETR4"])

    def test_asset_followed_only_by_a_portfolio_does_not_fail_the_job(self):
        assets = MagicMock()
        assets.list_active.return_value = [
            {"id": 1, "symbol": "RARO3", "forecast_enabled": False},
            {"id": 2, "symbol": "PETR4", "forecast_enabled": True},
        ]
        source = FakeSource({"RARO3": _bars(sessions=_SESSIONS[-10:-1]), "PETR4": _bars()})
        report = ingest_bars(source, assets, FakeBars(), _NOW, pause=0)
        self.assertEqual((report.others_missing, report.stale), (["RARO3"], []))
        self.assertTrue(report.is_acceptable)

    def test_todays_open_session_is_not_stored(self):
        repo = FakeBars()
        self._run(FakeSource({"PETR4": _bars(sessions=[_SESSIONS[-1], date(2026, 12, 29)])}), repo)
        self.assertEqual(max(repo.rows[1]), _SESSIONS[-1])

    def test_five_percent_of_failures_is_the_limit(self):
        self.assertTrue(BarsReport(assets=100, failed=["x"] * 3, stale=["y"] * 2).is_acceptable)
        self.assertFalse(BarsReport(assets=100, failed=["x"] * 6).is_acceptable)
        self.assertFalse(BarsReport(assets=0).is_acceptable)


class IngestBenchmarkTests(unittest.TestCase):
    def test_continues_from_the_last_value_and_drops_the_open_session(self):
        provider, repo = MagicMock(source="fake"), MagicMock()
        repo.last_date.return_value = _SESSIONS[-2]
        closed = BenchmarkPoint(_SESSIONS[-1], 1.0)
        provider.fetch_values.return_value = [closed, BenchmarkPoint(date(2026, 12, 29), 2.0)]
        ingest_benchmark(Benchmark.IBOV, provider, repo, _NOW)
        provider.fetch_values.assert_called_once_with(_SESSIONS[-2])
        self.assertEqual(repo.upsert.call_args.args[1], [closed])


def _listed(symbol, asset_class=AssetClass.STOCK):
    return ListedAsset(symbol, symbol, asset_class)


class UniverseTests(unittest.TestCase):
    def test_minimum_of_fiis_replaces_the_least_traded_of_the_others(self):
        ranked = [_listed(f"S{n}") for n in range(8)] + [
            _listed(f"F{n}", AssetClass.FII) for n in range(5)
        ]
        chosen = {asset.symbol for asset in select_universe(ranked, size=8, min_fiis=3)}
        self.assertEqual(chosen, {"F0", "F1", "F2", "S0", "S1", "S2", "S3", "S4"})

    def test_fiis_above_the_minimum_compete_normally(self):
        ranked = [_listed(f"F{n}", AssetClass.FII) for n in range(4)] + [_listed("S0")]
        chosen = {asset.symbol for asset in select_universe(ranked, size=4, min_fiis=2)}
        self.assertEqual(chosen, {"F0", "F1", "F2", "F3"})

    def _refresh(self, source, listed, repo):
        catalog = MagicMock()
        catalog.list_assets.return_value = listed
        with patch.object(b3_universe, "UNIVERSE_SIZE", 1):
            return refresh_universe(catalog, source, repo, date(2026, 12, 29), pause=0)

    def test_order_of_the_listing_does_not_matter(self):
        # A lista vem pelo volume do dia: com o pregão aberto, um ativo líquido
        # aparece lá embaixo e não pode ficar de fora por isso.
        repo = MagicMock()
        repo.replace_forecast_universe.return_value = []
        quiet = [DailyBar(day, 10.0, 10.0, 10.0, 10.0, 10.0, 1) for day in _SESSIONS[-40:]]
        symbols = [f"Q{n}" for n in range(300)]
        source = FakeSource({symbol: quiet for symbol in symbols} | {"SUZB3": _bars()})
        self._refresh(source, [_listed(s) for s in [*symbols, "SUZB3"]], repo)
        chosen = repo.replace_forecast_universe.call_args.args[1]
        self.assertIn("SUZB3", [asset.symbol for asset in chosen])

    def test_recent_listing_does_not_qualify(self):
        repo = MagicMock()
        repo.replace_forecast_universe.return_value = []
        source = FakeSource({"NOVA3": _bars(sessions=_SESSIONS[-5:]), "PETR4": _bars()})
        self._refresh(source, [_listed("NOVA3"), _listed("PETR4")], repo)
        chosen = repo.replace_forecast_universe.call_args.args[1]
        self.assertEqual([asset.symbol for asset in chosen], ["PETR4"])

    def test_every_listed_asset_can_be_found_for_a_portfolio(self):
        repo = MagicMock()
        repo.replace_forecast_universe.return_value = []
        source = FakeSource({"NOVA3": [], "PETR4": _bars()})
        self._refresh(source, [_listed("NOVA3"), _listed("PETR4")], repo)
        registered = repo.register_listed.call_args.args[1]
        self.assertEqual([asset.symbol for asset in registered], ["NOVA3", "PETR4"])

    def test_source_outage_keeps_the_current_universe(self):
        repo = MagicMock()
        source = FakeSource({"AAAA3": MarketDataError("HTTP 429"), "PETR4": _bars()})
        with self.assertRaises(MarketDataError):
            self._refresh(source, [_listed("AAAA3"), _listed("PETR4")], repo)
        repo.replace_forecast_universe.assert_not_called()


class RepositoryTests(unittest.TestCase):
    def test_registering_never_changes_an_asset_already_there(self):
        supabase = MagicMock()
        AssetsRepository(supabase).register_listed("b3", [_listed("NOVA3")])
        upsert = supabase.table.return_value.upsert.call_args
        self.assertTrue(upsert.kwargs["ignore_duplicates"])
        self.assertFalse(upsert.args[0][0]["is_active"])

    def test_bars_are_written_oldest_first(self):
        supabase = MagicMock()
        DailyBarsRepository(supabase).upsert(7, list(reversed(_bars())), "fake")
        rows = supabase.table.return_value.upsert.call_args.args[0]
        self.assertEqual([row["trade_date"] for row in rows], sorted(r["trade_date"] for r in rows))
        self.assertEqual((rows[0]["asset_id"], rows[0]["source"]), (7, "fake"))

    def test_who_leaves_the_universe_only_loses_the_forecast(self):
        supabase = MagicMock()
        table = supabase.table.return_value
        enabled = table.select.return_value.eq.return_value.eq.return_value.execute
        enabled.return_value.data = [{"symbol": "PETR4"}, {"symbol": "OIBR3"}]
        left = AssetsRepository(supabase).replace_forecast_universe("b3", [_listed("PETR4")])
        self.assertEqual(left, ["OIBR3"])
        table.update.assert_called_once_with({"forecast_enabled": False})


class B3DailyJobTests(unittest.TestCase):
    def _run(self, benchmarks, simulation):
        """Exit code and what was recorded about the run."""
        import jobs

        with (
            patch.object(sys, "argv", ["jobs.py", "b3-daily"]),
            patch.object(jobs, "setup_logging"),
            patch.object(jobs, "AssetsRepository"),
            patch.object(jobs, "DailyBarsRepository"),
            patch.object(jobs, "BenchmarksRepository"),
            patch.object(jobs, "IngestionRunsRepository") as runs,
            patch.object(jobs, "ingest_bars", return_value=BarsReport(assets=1, rows=5)),
            patch.object(jobs, "ingest_benchmark", side_effect=benchmarks),
            patch.object(jobs, "SimulationsRepository"),
            patch.object(jobs, "CorporateEventsRepository"),
            patch.object(jobs, "settle_simulations", side_effect=[simulation]),
        ):
            runs.return_value.splits_since.return_value = []
            code = jobs.main()
        return code, runs.return_value.record.call_args.kwargs

    def test_benchmark_failure_is_recorded_and_fails_the_job(self):
        code, recorded = self._run([MarketDataError("x"), 3], SettlementReport())
        self.assertEqual((code, recorded["rows_written"]), (1, 8))
        self.assertEqual(recorded["error"], "CDI: MarketDataError")

    def test_simulation_without_its_migration_changes_nothing(self):
        code, recorded = self._run([2, 3], APIError({"code": "PGRST202"}))
        self.assertEqual((code, recorded["error"]), (0, None))

    def test_simulation_failure_is_visible_after_everything_was_stored(self):
        code, recorded = self._run([2, 3], SettlementReport(portfolios=2, failed=1))
        self.assertEqual((code, recorded["rows_written"]), (1, 10))
        self.assertEqual(recorded["error"], "simulação: 1 carteiras")


if __name__ == "__main__":
    unittest.main()
