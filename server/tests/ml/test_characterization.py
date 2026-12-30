"""Caracterização: a mesma rodada, com semente fixa, publica os mesmos números.

``golden_training.json`` foi gravado com o código anterior à troca por scikit-learn.
Para regravar, só quando a mudança de resultado for intencional:
``uv run python -m tests.ml.test_characterization``.
"""

import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from app.ml.inference import build_forecast_rows, build_metrics_record
from app.ml.training import candidate_factories, run_training
from tests.ml.synthetic import make_market, ml_config

_GOLDEN = Path(__file__).with_name("golden_training.json")
_RUN_AT = pd.Timestamp("2026-08-23T00:10:00", tz="UTC")
_RELATIVE_TOLERANCE = 1e-9
_ABSOLUTE_TOLERANCE = 1e-12
_SCENARIOS = {
    "drift": ("naive", "drift"),
    "ridge": ("naive", "ridge"),
    "gbm": ("naive", "gbm"),
    "todos": ("naive", "drift", "ridge", "gbm"),
}


def _market() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Três ativos completos, um com buraco na série e um listado no meio da validação."""
    features, klines = make_market(("AAAUSDT", "BBBUSDT", "CCCUSDT"), days=200)
    late_features, late_klines = make_market(("DDDUSDT",), "2024-05-10", days=70, seed=3)
    features = pd.concat([features, late_features], ignore_index=True)
    klines = pd.concat([klines, late_klines], ignore_index=True)
    # atr_14/close é constante em make_market a menos de arredondamento, e o scaler antigo
    # ampliava esse ruído até desvio 1. O StandardScaler zera a coluna; aqui ela varia.
    features["atr_14"] *= 1.0 + 0.1 * np.sin(np.arange(len(features)) / 5.0)
    gap = klines["open_time"].between("2024-03-10", "2024-03-14") & (klines["symbol"] == "BBBUSDT")
    return features, klines[~gap]


def _run(names: tuple[str, ...]) -> dict:
    config = ml_config(min_history_days=35).model_copy(
        update={"models": {"gbm": {"n_estimators": 40}}}
    )
    factories = {name: candidate_factories(config)[name] for name in names}
    outcome = run_training(
        *_market(), config, git_sha="abc1234", run_date=_RUN_AT, factories=factories
    )
    return {
        "metrics": build_metrics_record(outcome, _RUN_AT, "abc1234", published_fallback=False),
        "predictions": build_forecast_rows(outcome, run_at=_RUN_AT),
        "validation": outcome.validation_predictions.to_dict(orient="list"),
    }


class CharacterizationTests(unittest.TestCase):
    maxDiff = None

    def test_same_run_publishes_the_same_numbers(self):
        golden = json.loads(_GOLDEN.read_text(encoding="utf-8"))
        for scenario, names in _SCENARIOS.items():
            with self.subTest(scenario):
                self._assert_same(_run(names), golden[scenario], scenario)

    def _assert_same(self, actual, expected, path: str):
        if isinstance(expected, dict):
            self.assertEqual(list(actual), list(expected), path)
            for key in expected:
                self._assert_same(actual[key], expected[key], f"{path}.{key}")
        elif isinstance(expected, list):
            self.assertEqual(len(actual), len(expected), path)
            for index, item in enumerate(expected):
                self._assert_same(actual[index], item, f"{path}[{index}]")
        elif isinstance(expected, float):
            tolerance = max(_ABSOLUTE_TOLERANCE, _RELATIVE_TOLERANCE * abs(expected))
            self.assertAlmostEqual(actual, expected, delta=tolerance, msg=path)
        else:
            self.assertEqual(actual, expected, path)


if __name__ == "__main__":
    golden = {scenario: _run(names) for scenario, names in _SCENARIOS.items()}
    _GOLDEN.write_text(json.dumps(golden, indent=1) + "\n", encoding="utf-8")
