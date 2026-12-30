"""Testes dos folds walk-forward: embargo estrito, sem sobreposição, treino crescente."""

import unittest

import pandas as pd

from app.ml.config import SplitsConfig
from app.ml.evaluation.walkforward import walk_forward_folds

_SPLITS = SplitsConfig(embargo_days=7, validation_days=120, n_folds=4)


def _dates(days: int) -> pd.Series:
    return pd.Series(pd.date_range("2023-01-01", periods=days, freq="D", tz="UTC"))


class WalkForwardFoldsTests(unittest.TestCase):
    def test_folds_are_chronological_contiguous_and_embargoed(self):
        dates = _dates(400)
        folds = walk_forward_folds(dates, _SPLITS)
        self.assertEqual(len(folds), 4)
        for fold in folds:
            # Com embargo=7, um target de treino y_7 termina um dia antes da janela avaliada.
            self.assertEqual((fold.eval_dates.min() - fold.train_dates.max()).days, 8)
            self.assertEqual(fold.train_dates.min(), dates.min())
            self.assertEqual(len(fold.eval_dates), 30)
        # Janelas de avaliação cobrem o fim da série sem buraco nem sobreposição.
        for earlier, later in zip(folds, folds[1:]):
            self.assertEqual((later.eval_dates.min() - earlier.eval_dates.max()).days, 1)
        self.assertEqual(folds[-1].eval_dates.max(), dates.max())

    def test_missing_days_and_repeated_dates_do_not_move_the_windows(self):
        dates = _dates(400)
        with_holes = pd.concat([dates.drop(range(270, 280)), dates.tail(50)])
        for full, holed in zip(
            walk_forward_folds(dates, _SPLITS), walk_forward_folds(with_holes, _SPLITS), strict=True
        ):
            pd.testing.assert_index_equal(full.train_dates, holed.train_dates)
            pd.testing.assert_index_equal(full.eval_dates, holed.eval_dates)

    def test_too_many_folds_for_history_raises(self):
        with self.assertRaises(ValueError):
            walk_forward_folds(_dates(100), _SPLITS)


if __name__ == "__main__":
    unittest.main()
