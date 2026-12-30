"""Closing a research cycle."""

from datetime import date
from unittest.mock import MagicMock

import pandas as pd

from app.ingestion import b3_universe
from app.market_data.models import AssetClass, BenchmarkPoint, DailyBar, ListedAsset
from app.ml.b3 import history, research
from app.ml.b3.evaluation import Report
from app.ml.b3.targets import Target


def _result(target, horizon, model, gain, failures):
    report = Report(target, horizon, model, gain, (gain,), 0.001, 252)
    return {**report.as_dict(), "failures": failures}


def _results(**passed):
    """One failed candidate per target and horizon; ``passed`` adds good ones to range/5."""
    results = [
        _result(str(target), horizon, "weak", 0.5, ["p = 0.500, sem significância"])
        for target in Target
        for horizon in (5, 21, 63)
    ]
    return results + [_result("range", 5, name, gain, []) for name, gain in passed.items()]


_DATASET = pd.DataFrame({"trade_date": [pd.Timestamp("2026-12-28")]})


def test_final_period_stays_closed_when_nobody_passes(monkeypatch):
    def opened(*_args):
        raise AssertionError("período final aberto sem candidato aprovado")

    monkeypatch.setattr(research, "split_periods", opened)
    cycle = research.confirm(_DATASET, _results())
    assert {decision["model"] for decision in cycle["decisions"]} == {None}


def test_only_the_best_approved_candidate_is_confirmed(monkeypatch):
    judged = []

    def evaluate(target, horizon, name, build, splits):
        judged.append(name)
        return Report(target, horizon, name, -0.1, (-0.1,), 0.9, 252, 0.8, 0.8)

    monkeypatch.setattr(research, "split_periods", lambda *_: (None, []))
    monkeypatch.setattr(research, "evaluate", evaluate)
    cycle = research.confirm(_DATASET, _results(scaled=0.03, blend=0.04))
    assert judged == ["blend"]  # reprovado no final, e o segundo colocado não é tentado
    assert cycle["decisions"][3]["model"] is None
    assert cycle["decisions"][3]["final"]["failures"]


def test_the_first_run_downloads_the_prices_without_a_database(monkeypatch, tmp_path):
    day = date(2026, 12, 28)
    asset = ListedAsset("AAAA3", "Exemplo SA", AssetClass.STOCK)
    bar = DailyBar(day, 10.0, 11.0, 9.0, 10.5, 10.5, 1000)
    catalog, yahoo, index = MagicMock(), MagicMock(), MagicMock()
    catalog.list_assets.return_value = [asset]
    yahoo.fetch_bars.return_value = [bar] * 60
    index.fetch_values.return_value = [BenchmarkPoint(day, 150_000.0)]
    monkeypatch.setattr(b3_universe, "UNIVERSE_SIZE", 1)
    monkeypatch.setattr(history, "BrapiCatalog", lambda _client: catalog)
    monkeypatch.setattr(history, "YahooDailyBars", lambda _client: yahoo)
    monkeypatch.setattr(history, "YahooIbovespa", lambda _client: index)
    monkeypatch.setattr(history, "closed_sessions", lambda _now: [day])
    monkeypatch.setattr(history, "keep_valid", lambda bars, _sessions: bars[:1])
    monkeypatch.setattr("time.sleep", lambda _seconds: None)

    prices = history.load_research_history(tmp_path)
    assert prices.bars["symbol"].tolist() == ["AAAA3"]
    assert prices.ibov.tolist() == [150_000.0]
