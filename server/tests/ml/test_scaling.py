"""Escala dentro do Pipeline: estatísticas só do treino e corte em ±sigma."""

import unittest

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator

from app.ml.scaling import with_scaling


class _Echo(BaseEstimator):
    """Devolve o que o modelo recebe: deixa a escala visível para o teste."""

    def fit(self, X, y):
        self.fitted_ = True
        return self

    def predict(self, X):
        return X


def _frame(values) -> pd.DataFrame:
    return pd.DataFrame({"symbol": "AAA", "a": np.asarray(values, dtype=float)})


def _fitted(values, clip_sigma: float = 10.0):
    train = _frame(values)
    return with_scaling(_Echo(), clip_sigma).fit(train, train[["a"]])


class WithScalingTests(unittest.TestCase):
    def test_statistics_come_from_train_only(self):
        model = _fitted([8.0, 12.0])  # média 10, desvio populacional 2
        self.assertEqual(model.predict(_frame([10.0, 14.0]))["a"].tolist(), [0.0, 2.0])

    def test_symbol_and_index_reach_the_model_untouched(self):
        rows = _frame([8.0, 12.0]).set_axis([7, 3])
        result = _fitted([8.0, 12.0]).predict(rows)
        self.assertEqual(result["symbol"].tolist(), ["AAA", "AAA"])
        self.assertEqual(result.index.tolist(), [7, 3])

    def test_constant_column_does_not_explode(self):
        self.assertEqual(_fitted([3.0, 3.0]).predict(_frame([3.0]))["a"].tolist(), [0.0])

    def test_outliers_are_clipped_at_sigma(self):
        result = _fitted([8.0, 12.0], clip_sigma=3.0).predict(_frame([1e9, -1e9]))
        self.assertEqual(result["a"].tolist(), [3.0, -3.0])


if __name__ == "__main__":
    unittest.main()
