"""Every candidate: shape, order, determinism and blindness to the future."""

import numpy as np
import pytest

from app.ml.b3 import models
from app.ml.b3.dataset import build_dataset
from app.ml.b3.history import History
from app.ml.b3.models import CANDIDATES
from app.ml.b3.targets import Target
from tests.ml.b3_synthetic import synthetic_history

_HORIZON = 5
_ALL = [(target, name) for target, options in CANDIDATES.items() for name in options]


@pytest.fixture(autouse=True)
def few_trees(monkeypatch):
    """The properties tested here do not depend on the number of trees."""
    monkeypatch.setitem(models._LIGHTGBM, "n_estimators", 20)
    monkeypatch.setitem(models._CATBOOST, "iterations", 20)


@pytest.fixture(scope="module")
def dataset():
    return build_dataset(synthetic_history(sessions=560))


def _split(dataset, target):
    known = dataset[dataset[target.column(_HORIZON)].notna()]
    return known[known["session"] < 500], known[known["session"] >= 520]


@pytest.mark.parametrize(("target", "name"), _ALL)
def test_same_data_gives_the_same_usable_forecast(dataset, target, name):
    train, later = _split(dataset, target)
    first, second = (
        CANDIDATES[target][name]().fit(train, _HORIZON).predict(later) for _ in range(2)
    )
    np.testing.assert_array_equal(first, second)
    assert len(first) == len(later)
    assert np.isfinite(first).all()
    if target is Target.VOLATILITY:
        assert (first > 0).all()
    if target is Target.RANGE:
        assert (np.diff(first, axis=1) >= 0).all()


@pytest.mark.parametrize(("target", "name"), _ALL)
def test_forecast_does_not_change_when_the_future_changes(target, name):
    """Rewrites every price after the origin and expects the same forecast."""
    history = synthetic_history(sessions=560)
    origin = history.ibov.index[520]
    bars, ibov = history.bars.copy(), history.ibov.copy()
    later = bars["trade_date"] > origin
    bars.loc[later, ["open", "high", "low", "close", "adj_close"]] *= 3
    ibov[ibov.index > origin] /= 2

    forecasts = []
    for version in (history, History(bars, ibov)):
        dataset = build_dataset(version)
        today = dataset[dataset["trade_date"] == origin]
        # Só entra no treino o alvo que já terminou na data da previsão.
        train = dataset[dataset["session"] <= today["session"].iloc[0] - _HORIZON]
        forecasts.append(CANDIDATES[target][name]().fit(train, _HORIZON).predict(today))
    np.testing.assert_array_equal(*forecasts)
