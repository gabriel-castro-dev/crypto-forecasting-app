"""Closing a research cycle."""

import pandas as pd

from app.ml.b3 import research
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
