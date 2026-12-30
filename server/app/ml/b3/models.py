"""Candidates of each target.

All of them learn a number **relative to the baseline** (variance ratio or
standardized return), so a model with nothing to say stays close to it. They
share ``fit(train, horizon)`` and ``predict(frame)``, and expect rows whose
target is known.
"""

from collections.abc import Callable
from typing import Protocol, Self

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from lightgbm import LGBMRegressor
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import GammaRegressor, Ridge
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.ml.b3.dataset import FEATURES, VOLATILITY_FEATURES
from app.ml.b3.protocol import CALIBRATION_SHARE, EMBARGO, QUANTILES, SEED, THREADS
from app.ml.b3.targets import Target

# Sem busca de hiperparâmetros: cada tentativa seria mais um teste a descontar.
# Folhas grandes porque linhas vizinhas repetem quase o mesmo alvo.
_LIGHTGBM = {
    "n_estimators": 300,
    "learning_rate": 0.03,
    "num_leaves": 15,
    "min_child_samples": 1000,
    "subsample": 0.7,
    "subsample_freq": 1,
    "colsample_bytree": 0.7,
    "reg_lambda": 10.0,
    "random_state": SEED,
    "n_jobs": THREADS,
    "deterministic": True,
    "force_row_wise": True,
    "verbose": -1,
}
_CATBOOST = {
    "iterations": 400,
    "learning_rate": 0.05,
    "depth": 5,
    "l2_leaf_reg": 10.0,
    "random_seed": SEED,
    "thread_count": THREADS,
    "allow_writing_files": False,
    "verbose": False,
}
_CATEGORY = "asset_class"


class Model(Protocol):
    def fit(self, train: pd.DataFrame, horizon: int) -> Self: ...

    def predict(self, frame: pd.DataFrame) -> np.ndarray: ...


def _linear(estimator: GammaRegressor | Ridge, numeric: list[str]) -> Pipeline:
    return make_pipeline(
        make_column_transformer(
            (make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), numeric),
            (OneHotEncoder(handle_unknown="ignore"), [_CATEGORY]),
        ),
        estimator,
    )


def _design(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[[*FEATURES, _CATEGORY]]


def _catboost(loss: str) -> CatBoostRegressor:
    return CatBoostRegressor(loss_function=loss, cat_features=[_CATEGORY], **_CATBOOST)


class HarVolatility:
    """Gamma regression on log variances of several windows (HAR), L2-regularized."""

    def fit(self, train: pd.DataFrame, horizon: int) -> Self:
        self._pipeline = _linear(
            GammaRegressor(alpha=1e-3, max_iter=1000), list(VOLATILITY_FEATURES)
        )
        self._base = f"base_var_{horizon}"
        self._pipeline.fit(train, train[Target.VOLATILITY.column(horizon)] / train[self._base])
        return self

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        return self._pipeline.predict(frame) * frame[self._base].to_numpy(dtype=np.float64)


class BlendedVolatility(HarVolatility):
    """Geometric mean of the HAR and the baseline: they err in different regimes."""

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        return np.sqrt(super().predict(frame) * frame[self._base].to_numpy(dtype=np.float64))


class LightGbmVolatility:
    def fit(self, train: pd.DataFrame, horizon: int) -> Self:
        self._base = f"base_var_{horizon}"
        self._model = LGBMRegressor(objective="gamma", **_LIGHTGBM)
        self._model.fit(
            _design(train), train[Target.VOLATILITY.column(horizon)] / train[self._base]
        )
        return self

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        return self._model.predict(_design(frame)) * frame[self._base].to_numpy(dtype=np.float64)


class CatBoostVolatility:
    """CatBoost has no gamma loss: squared error on the log, then a scale correction."""

    def fit(self, train: pd.DataFrame, horizon: int) -> Self:
        self._base = f"base_var_{horizon}"
        ratio = (train[Target.VOLATILITY.column(horizon)] / train[self._base]).to_numpy(np.float64)
        self._model = _catboost("RMSE").fit(_design(train), np.log(ratio))
        # Exponencial da média do log subestima a média; esta escala minimiza o QLIKE.
        self._scale = float(np.mean(ratio / np.exp(self._model.predict(_design(train)))))
        return self

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        ratio = np.exp(self._model.predict(_design(frame))) * self._scale
        return ratio * frame[self._base].to_numpy(dtype=np.float64)


class ScaledRange:
    """Predicted volatility times the quantiles of the standardized return."""

    def __init__(self, volatility: Callable[[], Model]):
        self._build_volatility = volatility

    def fit(self, train: pd.DataFrame, horizon: int) -> Self:
        self._horizon = horizon
        self._volatility = self._build_volatility().fit(train, horizon)
        standardized = train[Target.RANGE.column(horizon)] / self._scale(train)
        self._quantiles = np.quantile(standardized, QUANTILES)
        return self

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        return self._scale(frame)[:, None] * self._quantiles

    def _scale(self, frame: pd.DataFrame) -> np.ndarray:
        return np.sqrt(self._volatility.predict(frame) * self._horizon)


class ConformalRange:
    """Quantile boosting whose edges are corrected on a later stretch of the training data."""

    def __init__(self, fit_quantiles: Callable[[pd.DataFrame, np.ndarray], Callable]):
        self._fit_quantiles = fit_quantiles

    def fit(self, train: pd.DataFrame, horizon: int) -> Self:
        self._horizon = horizon
        start = train["session"].quantile(1 - CALIBRATION_SHARE)
        earlier = train[train["session"] < start - EMBARGO]
        later = train[train["session"] >= start]
        self._predict = self._fit_quantiles(_design(earlier), self._standardize(earlier))
        actual, predicted = self._standardize(later), self._predict(_design(later))
        self._shift = [
            np.quantile(actual - predicted[:, 0], QUANTILES[0]),
            0.0,
            np.quantile(actual - predicted[:, 2], QUANTILES[2]),
        ]
        return self

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        quantiles = np.sort(self._predict(_design(frame)) + self._shift, axis=1)
        return self._scale(frame)[:, None] * quantiles

    def _scale(self, frame: pd.DataFrame) -> np.ndarray:
        variance = frame[f"base_var_{self._horizon}"].to_numpy(dtype=np.float64)
        return np.sqrt(variance * self._horizon)

    def _standardize(self, frame: pd.DataFrame) -> np.ndarray:
        return frame[Target.RANGE.column(self._horizon)].to_numpy() / self._scale(frame)


def _lightgbm_quantiles(design: pd.DataFrame, target: np.ndarray) -> Callable:
    models = [
        LGBMRegressor(objective="quantile", alpha=level, **_LIGHTGBM).fit(design, target)
        for level in QUANTILES
    ]
    return lambda frame: np.column_stack([model.predict(frame) for model in models])


def _catboost_quantiles(design: pd.DataFrame, target: np.ndarray) -> Callable:
    levels = ",".join(map(str, QUANTILES))
    return _catboost(f"MultiQuantile:alpha={levels}").fit(design, target).predict


class RankedReturn:
    """Orders the assets of a session by expected return relative to the Ibovespa."""

    def __init__(self, build_estimator: Callable[[], object]):
        self._build_estimator = build_estimator

    def fit(self, train: pd.DataFrame, horizon: int) -> Self:
        target = _session_ranks(train, [Target.RELATIVE.column(horizon)]).iloc[:, 0]
        self._estimator = self._build_estimator()
        self._estimator.fit(self._ranked_design(train), target)
        return self

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        return self._estimator.predict(self._ranked_design(frame))

    @staticmethod
    def _ranked_design(frame: pd.DataFrame) -> pd.DataFrame:
        return (
            _session_ranks(frame, list(FEATURES)).fillna(0.0).assign(asset_class=frame[_CATEGORY])
        )


def _session_ranks(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Position of each asset among those of the same session, from -0.5 to 0.5."""
    ranks = frame.groupby("session")[columns].rank(pct=True) - 0.5
    return ranks.astype(np.float32)


CANDIDATES: dict[Target, dict[str, Callable[[], Model]]] = {
    Target.VOLATILITY: {
        "har": HarVolatility,
        "blend": BlendedVolatility,
        "lightgbm": LightGbmVolatility,
        "catboost": CatBoostVolatility,
    },
    Target.RANGE: {
        "scaled": lambda: ScaledRange(HarVolatility),
        "blend": lambda: ScaledRange(BlendedVolatility),
        "lightgbm": lambda: ConformalRange(_lightgbm_quantiles),
        "catboost": lambda: ConformalRange(_catboost_quantiles),
    },
    Target.RELATIVE: {
        "ridge": lambda: RankedReturn(lambda: _linear(Ridge(), list(FEATURES))),
        "lightgbm": lambda: RankedReturn(lambda: LGBMRegressor(**_LIGHTGBM)),
        "catboost": lambda: RankedReturn(lambda: _catboost("RMSE")),
    },
}
