"""Splits, scores and gate of the B3 models."""

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import mean_gamma_deviance, mean_pinball_loss

from app.ml.b3.evaluation import Report, better_than_zero, failures, split_periods
from app.ml.b3.protocol import EMBARGO
from app.ml.b3.targets import Target, compare, pinball, qlike


def _calendar(sessions: int = 2600, assets: int = 25) -> pd.DataFrame:
    session = np.repeat(np.arange(sessions), assets)
    rng = np.random.default_rng(0)
    frame = pd.DataFrame({"session": session})
    for horizon in (5, 21, 63):
        value = rng.normal(size=len(frame))
        frame[f"target_relative_{horizon}"] = np.where(session < sessions - horizon, value, np.nan)
    return frame


@pytest.mark.parametrize("horizon", [5, 63])
def test_training_targets_end_before_the_evaluation_starts(horizon):
    final, folds = split_periods(_calendar(), Target.RELATIVE, horizon)
    assert len(folds) == 6
    for train, evaluation in [*folds, final]:
        assert train["session"].max() + EMBARGO < evaluation["session"].min()
        assert evaluation["session"].nunique() == 252
    assert folds[-1][1]["session"].max() + EMBARGO < final[1]["session"].min()


def test_every_horizon_opens_the_same_final_period():
    dataset = _calendar()
    ranges = {
        tuple(split_periods(dataset, Target.RELATIVE, h)[0][1]["session"].agg(["min", "max"]))
        for h in (5, 21, 63)
    }
    assert ranges == {(2285, 2536)}


def test_losses_match_scikit_learn():
    rng = np.random.default_rng(1)
    actual, predicted = rng.gamma(2, 1, 50), rng.gamma(2, 1, 50)
    assert np.isclose(2 * qlike(actual, predicted).mean(), mean_gamma_deviance(actual, predicted))
    quantiles = np.sort(rng.normal(size=(50, 3)), axis=1)
    expected = np.mean(
        [mean_pinball_loss(actual, quantiles[:, i], alpha=a) for i, a in enumerate((0.1, 0.5, 0.9))]
    )
    assert np.isclose(pinball(actual, quantiles).mean(), expected)


def test_perfect_and_constant_rankings():
    frame = _calendar(sessions=80)
    frame = frame[frame["target_relative_5"].notna()]
    actual = frame["target_relative_5"].to_numpy()
    assert np.isclose(compare(Target.RELATIVE, frame, 5, actual).gain, 1.0)
    assert compare(Target.RELATIVE, frame, 5, np.zeros(len(frame))).gain == 0.0


def test_overlapping_targets_are_not_taken_for_evidence():
    """Pure noise averaged over 63 sessions should rarely look significant."""
    rng = np.random.default_rng(3)
    window = np.ones(63) / 63
    rejected = [
        better_than_zero(np.convolve(rng.normal(size=1512 + 62), window, "valid")) < 0.05
        for _ in range(300)
    ]
    assert np.mean(rejected) < 0.10


def _report(**changes) -> Report:
    values = dict(
        target="range",
        horizon=5,
        model="scaled",
        gain=0.05,
        fold_gains=(0.04, 0.06),
        p_value=0.001,
        sessions=504,
        coverage=0.8,
    )
    return Report(**{**values, **changes})


def test_gate_needs_every_condition():
    assert failures(_report(), tests=3) == []
    for broken in (
        {"gain": 0.019},
        {"fold_gains": (0.1, -0.001)},
        {"p_value": 0.02},
        {"coverage": 0.86},
    ):
        assert len(failures(_report(**broken), tests=3)) == 1, broken
