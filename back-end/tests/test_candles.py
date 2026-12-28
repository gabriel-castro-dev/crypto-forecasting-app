"""Buracos no histórico diário (app.core.candles.missing_days)."""

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.candles import missing_days

_AS_OF = pd.Timestamp("2026-12-28 15:00", tz="UTC")


def _day(value):
    return pd.Timestamp(value, tz="UTC")


class MissingDaysTests(unittest.TestCase):
    def test_reports_only_the_days_without_a_candle(self):
        times = pd.Series(["2026-12-24", "2026-12-25", "2026-12-27"])
        self.assertEqual(missing_days(times, _day("2026-12-24"), _AS_OF), [_day("2026-12-26")])

    def test_the_open_day_is_never_a_gap(self):
        times = pd.Series(["2026-12-26", "2026-12-27"])
        self.assertEqual(missing_days(times, _day("2026-12-26"), _AS_OF), [])

    def test_days_before_the_listing_are_not_gaps(self):
        times = pd.Series(["2026-12-26", "2026-12-27"])
        self.assertEqual(missing_days(times, _day("2020-01-01"), _AS_OF), [])

    def test_a_series_that_stopped_is_reported_until_the_last_closed_day(self):
        # Caso real: coleta parada em 27/10/2026.
        gaps = missing_days(pd.Series(["2026-10-27"]), _day("2026-10-27"), _AS_OF)
        self.assertEqual((gaps[0], gaps[-1]), (_day("2026-10-28"), _day("2026-12-27")))

    def test_without_any_candle_the_whole_window_is_missing(self):
        gaps = missing_days(pd.Series([], dtype="object"), _day("2026-12-25"), _AS_OF)
        self.assertEqual(len(gaps), 3)


if __name__ == "__main__":
    unittest.main()
