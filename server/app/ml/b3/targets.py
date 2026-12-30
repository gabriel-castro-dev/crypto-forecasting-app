"""The three things we forecast and how a forecast of each one is judged."""

from dataclasses import dataclass
from enum import StrEnum

import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.metrics import mean_pinball_loss

from app.ml.b3.dataset import quantile_columns
from app.ml.b3.protocol import MIN_GAIN, MIN_RANK_CORRELATION, QUANTILES

# Abaixo disso o ranking do dia é instável demais para virar uma observação.
_MIN_ASSETS_PER_SESSION = 20


class Target(StrEnum):
    VOLATILITY = "volatility"
    RANGE = "range"
    RELATIVE = "relative"

    def column(self, horizon: int) -> str:
        name = {"volatility": "var", "range": "return", "relative": "relative"}[self]
        return f"target_{name}_{horizon}"


@dataclass(frozen=True)
class SessionScores:
    """One value per session: assets of the same day are not independent evidence."""

    advantage: pd.Series  # positivo = melhor que a baseline
    reference: float  # perda média da baseline; 1 na força relativa

    @property
    def gain(self) -> float:
        return float(self.advantage.mean() / self.reference)


def baseline(target: Target, frame: pd.DataFrame, horizon: int) -> np.ndarray:
    if target is Target.VOLATILITY:
        return frame[f"base_var_{horizon}"].to_numpy(dtype=np.float64)
    if target is Target.RANGE:
        return frame[quantile_columns(horizon)].to_numpy(dtype=np.float64)
    return np.zeros(len(frame))


def minimum_gain(target: Target) -> float:
    return MIN_RANK_CORRELATION if target is Target.RELATIVE else MIN_GAIN


def compare(
    target: Target, frame: pd.DataFrame, horizon: int, predicted: np.ndarray
) -> SessionScores:
    """Score ``predicted`` against the baseline on the same rows."""
    actual = frame[target.column(horizon)].to_numpy(dtype=np.float64)
    session = frame["session"].to_numpy()
    if target is Target.RELATIVE:
        return SessionScores(_rank_correlation(session, actual, predicted), 1.0)
    loss = qlike if target is Target.VOLATILITY else pinball
    reference = _by_session(session, loss(actual, baseline(target, frame, horizon)))
    model = _by_session(session, loss(actual, predicted))
    return SessionScores(reference - model, float(reference.mean()))


def qlike(actual: np.ndarray, predicted: np.ndarray) -> np.ndarray:
    """Loss of a variance forecast, zero when perfect (half the gamma deviance)."""
    ratio = actual / predicted
    return ratio - np.log(ratio) - 1


def pinball(actual: np.ndarray, predicted: np.ndarray) -> np.ndarray:
    """Pinball loss of each row, averaged over the three quantiles."""
    # O sklearn devolve uma perda por coluna; transposto, cada linha vira coluna.
    losses = [
        mean_pinball_loss(
            actual[None, :], predicted[None, :, i], alpha=level, multioutput="raw_values"
        )
        for i, level in enumerate(QUANTILES)
    ]
    return np.mean(losses, axis=0)


def coverage(frame: pd.DataFrame, horizon: int, predicted: np.ndarray) -> float:
    """Share of outcomes inside the 10%-90% range. The promise is 80%."""
    actual = frame[Target.RANGE.column(horizon)].to_numpy()
    return float(np.mean((actual >= predicted[:, 0]) & (actual <= predicted[:, -1])))


def _by_session(session: np.ndarray, values: np.ndarray) -> pd.Series:
    return pd.Series(values).groupby(session).mean()


def _rank_correlation(session: np.ndarray, actual: np.ndarray, predicted: np.ndarray) -> pd.Series:
    """Spearman correlation of each session."""
    result = {}
    for day, rows in pd.Series(np.arange(len(session))).groupby(session):
        if len(rows) >= _MIN_ASSETS_PER_SESSION:
            ranks = rankdata(actual[rows]), rankdata(predicted[rows])
            constant = np.ptp(ranks[1]) == 0
            result[day] = 0.0 if constant else float(np.corrcoef(*ranks)[0, 1])
    return pd.Series(result, dtype=np.float64)
