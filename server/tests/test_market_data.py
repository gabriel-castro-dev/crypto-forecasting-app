"""Offline tests for the B3 sources, calendar and quality checks."""

import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx

from app.market_data.calendar import closed_sessions
from app.market_data.http import get_json
from app.market_data.models import AssetClass, DailyBar, MarketDataError
from app.market_data.providers.bcb import BcbCdi
from app.market_data.providers.brapi import BrapiCatalog
from app.market_data.providers.yahoo import YahooDailyBars
from app.market_data.quality import keep_valid, suspect_jumps, was_readjusted


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def _bar(day, close=10.0, adj_close=None, **changes):
    values = {"open": close, "high": close, "low": close, "volume": 100} | changes
    return DailyBar(trade_date=day, close=close, adj_close=adj_close or close, **values)


def _moment(day, hour):
    return int(datetime(day.year, day.month, day.day, hour, tzinfo=timezone.utc).timestamp())


class HttpTests(unittest.TestCase):
    def test_temporary_failure_is_retried(self):
        answers = iter([httpx.Response(429), httpx.Response(200, json={"ok": True})])
        with patch("app.market_data.http.time.sleep"):
            body = get_json(_client(lambda _request: next(answers)), "https://source.test/x")
        self.assertEqual(body, {"ok": True})

    def test_definitive_refusal_is_not_retried(self):
        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(404)

        with self.assertRaisesRegex(MarketDataError, "HTTP 404"):
            get_json(_client(handler), "https://source.test/x")
        self.assertEqual(len(calls), 1)

    def test_persistent_failure_becomes_a_domain_error(self):
        with patch("app.market_data.http.time.sleep"):
            with self.assertRaisesRegex(MarketDataError, "HTTP 503"):
                get_json(_client(lambda _request: httpx.Response(503)), "https://source.test/x")


class YahooTests(unittest.TestCase):
    def _fetch(self, timestamps, closes):
        quotes = {name: closes for name in ("open", "high", "low", "close")}
        quotes["volume"] = [10] * len(closes)
        body = {
            "chart": {
                "result": [
                    {
                        "timestamp": timestamps,
                        "indicators": {"quote": [quotes], "adjclose": [{"adjclose": closes}]},
                    }
                ]
            }
        }
        self.requests = []

        def handler(request):
            self.requests.append(request)
            return httpx.Response(200, json=body)

        return YahooDailyBars(_client(handler)).fetch_bars("PETR4", date(2026, 12, 1))

    def test_empty_prices_are_skipped_and_repeated_day_keeps_the_last(self):
        first, last = date(2026, 12, 22), date(2026, 12, 23)
        bars = self._fetch(
            [_moment(first, 13), _moment(last, 13), _moment(last, 20)], [None, 40.0, 41.0]
        )
        self.assertEqual([(bar.trade_date, bar.close) for bar in bars], [(last, 41.0)])
        self.assertIn("PETR4.SA", str(self.requests[0].url))

    def test_opening_under_daylight_saving_keeps_the_session_date(self):
        day = date(2016, 1, 4)
        self.assertEqual(self._fetch([_moment(day, 12)], [6.0])[0].trade_date, day)

    def test_unexpected_format_is_a_domain_error(self):
        client = _client(lambda _request: httpx.Response(200, json={"chart": {"result": None}}))
        with self.assertRaises(MarketDataError):
            YahooDailyBars(client).fetch_bars("PETR4", date(2026, 12, 1))

    def test_splits(self):
        def answer(result):
            handler = lambda _: httpx.Response(200, json={"chart": {"result": [result]}})  # noqa: E731
            return YahooDailyBars(_client(handler)).fetch_splits("BBAS3", date(2026, 12, 1))

        def event(day, numerator, denominator):
            return {"date": _moment(day, 13), "numerator": numerator, "denominator": denominator}

        later, first = date(2026, 12, 23), date(2026, 12, 22)
        splits = answer({"events": {"splits": {"b": event(later, 1, 10), "a": event(first, 2, 1)}}})
        self.assertEqual(
            [(s.ex_date, float(s.ratio)) for s in splits], [(first, 2.0), (later, 0.1)]
        )
        self.assertEqual(answer({"timestamp": []}), [])
        with self.assertRaises(MarketDataError):
            answer({"events": {"splits": {"a": {"date": 1}}}})


class BcbTests(unittest.TestCase):
    def test_long_period_is_split_into_windows_the_api_accepts(self):
        windows = []

        def handler(request):
            limits = [
                datetime.strptime(request.url.params[name], "%d/%m/%Y").date()
                for name in ("dataInicial", "dataFinal")
            ]
            windows.append(limits)
            return httpx.Response(
                200, json=[{"data": request.url.params["dataInicial"], "valor": "0.05"}]
            )

        points = BcbCdi(_client(handler)).fetch_values(date(2016, 1, 1))
        self.assertTrue(all(end - start < timedelta(days=3650) for start, end in windows))
        for (_, end), (start, _) in zip(windows, windows[1:], strict=False):
            self.assertEqual(start, end + timedelta(days=1))
        self.assertEqual(windows[-1][1], date.today())
        self.assertEqual(points[0].value, 0.05)


class BrapiTests(unittest.TestCase):
    def test_keeps_only_supported_classes(self):
        listings = {
            "stock": [
                {"stock": "SANB11", "name": "Santander", "close": 30, "volume": 10},
                {"stock": "PETR4F", "name": "Fracionário", "close": 40, "volume": 999},
            ],
            "fund": [
                {"stock": "HGLG11", "name": None, "close": 160, "volume": 5, "subType": "fii"},
                {"stock": "INFR11", "close": 90, "volume": 50, "subType": "fi-infra"},
            ],
            "bdr": [{"stock": "AAPL34", "close": None, "volume": 5, "subType": "bdr"}],
        }
        listings["stock"] = [{"subType": "unit"} | row for row in listings["stock"]]

        def handler(request):
            return httpx.Response(200, json={"stocks": listings[request.url.params["type"]]})

        assets = BrapiCatalog(_client(handler)).list_assets()
        self.assertEqual([asset.symbol for asset in assets], ["SANB11", "HGLG11", "AAPL34"])
        self.assertEqual(assets[1].name, "HGLG11")
        self.assertIs(assets[0].asset_class, AssetClass.STOCK)


class CalendarTests(unittest.TestCase):
    def test_session_counts_only_after_the_final_price(self):
        during = closed_sessions(datetime(2026, 12, 28, 21, 10, tzinfo=timezone.utc))
        after = closed_sessions(datetime(2026, 12, 28, 21, 30, tzinfo=timezone.utc))
        self.assertEqual(during[-1], date(2026, 12, 23))  # 24 e 25 sem pregão
        self.assertEqual(after[-1], date(2026, 12, 28))


class QualityTests(unittest.TestCase):
    day, next_day = date(2026, 12, 22), date(2026, 12, 23)

    def test_impossible_or_off_calendar_bars_are_dropped(self):
        good = _bar(self.day)
        bars = [
            good,
            _bar(date(2026, 12, 25)),
            _bar(self.day, high=9.0, low=11.0),
            _bar(self.day, low=0.0),
        ]
        self.assertEqual(keep_valid(bars, {self.day}), [good])

    def test_jump_uses_the_adjusted_price(self):
        split = [_bar(self.day, 100.0, adj_close=50.0), _bar(self.next_day, 50.0)]
        crash = [_bar(self.day, 100.0), _bar(self.next_day, 50.0)]
        self.assertEqual(suspect_jumps(split), [])
        self.assertEqual(suspect_jumps(crash), [(self.next_day, -0.5)])

    def test_payout_that_rewrites_the_past_is_detected(self):
        stored = {self.day: (10.0, 10.0)}
        self.assertFalse(was_readjusted(stored, [_bar(self.day), _bar(self.next_day)]))
        self.assertTrue(was_readjusted(stored, [_bar(self.day, 10.0, adj_close=9.95)]))
        self.assertTrue(was_readjusted(stored, [_bar(self.next_day)]))  # sem dia em comum


if __name__ == "__main__":
    unittest.main()
