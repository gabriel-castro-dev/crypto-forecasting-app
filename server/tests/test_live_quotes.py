"""Offline tests of the current price: source, shared cache, endpoint and calendar."""

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D

import httpx
import pytest
from test_api import ApiTestBase

from app.market_data.models import LiveQuote, MarketDataError
from app.market_data.providers.yahoo import YahooLiveQuotes
from app.services.current_quotes import CurrentQuotes
from app.services.live_quotes import LiveQuotes
from app.services.quotes import Quote


def brasilia(hour, minute=0, day=30):
    return datetime(2026, 12, day, hour, minute, tzinfo=timezone(timedelta(hours=-3)))


class FakeSource:
    source = "yahoo"
    delay = timedelta(minutes=15)

    def __init__(self, **prices):
        self.prices = {s: LiveQuote(D(p), brasilia(11, 40), D("40")) for s, p in prices.items()}
        self.calls = []
        self.error = None

    def fetch_quotes(self, symbols):
        self.calls.append(list(symbols))
        if self.error:
            raise self.error
        return {s: self.prices[s] for s in symbols if s in self.prices}


class Clock:
    def __init__(self, now=None):
        self.now = now or brasilia(12)

    def __call__(self):
        return self.now

    def advance(self, **delta):
        self.now += timedelta(**delta)


def yahoo(handler):
    return YahooLiveQuotes(httpx.Client(transport=httpx.MockTransport(handler)))


# Fonte


def test_yahoo_reads_several_assets_in_one_call():
    requests = []

    def handler(request):
        requests.append(request)
        # Formato medido em 30/12/2026.
        good = {"timestamp": [1798578330], "close": [42.11], "chartPreviousClose": 41.63}
        return httpx.Response(200, json={"PETR4.SA": good, "BOVA11.SA": {"close": [None]}})

    quotes = yahoo(handler).fetch_quotes(["PETR4", "BOVA11", "XXXX99"])
    assert [r.url.params["symbols"] for r in requests] == ["PETR4.SA,BOVA11.SA,XXXX99.SA"]
    at = datetime(2026, 12, 29, 21, 5, 30, tzinfo=timezone.utc)
    assert quotes == {"PETR4": LiveQuote(D("42.11"), at, D("41.63"))}


def test_yahoo_splits_what_does_not_fit_in_a_call():
    sizes = []

    def handler(request):
        sizes.append(request.url.params["symbols"].count(",") + 1)
        return httpx.Response(200, json={})

    yahoo(handler).fetch_quotes([f"TEST{n}" for n in range(25)])
    assert sizes == [20, 5]


def test_yahoo_refusal_is_not_retried():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(429)

    with pytest.raises(MarketDataError, match="HTTP 429"):
        yahoo(handler).fetch_quotes(["PETR4"])
    assert len(requests) == 1


# Cache


def test_a_price_is_read_once_a_minute():
    source, clock = FakeSource(PETR4="42"), Clock()
    live = LiveQuotes(source, clock)
    assert live.get(["PETR4"])["PETR4"].price == 42
    clock.advance(seconds=59)
    live.get(["PETR4", "PETR4"])
    assert len(source.calls) == 1
    clock.advance(seconds=1)
    live.get(["PETR4"])
    assert len(source.calls) == 2


def test_only_what_is_missing_is_asked():
    source = FakeSource(PETR4="42", BOVA11="165")
    live = LiveQuotes(source, Clock())
    live.get(["PETR4"])
    assert live.get(["PETR4", "BOVA11"]).keys() == {"PETR4", "BOVA11"}
    assert source.calls == [["PETR4"], ["BOVA11"]]


def test_people_asking_together_share_one_call():
    started, release = threading.Event(), threading.Event()

    class SlowSource(FakeSource):
        def fetch_quotes(self, symbols):
            started.set()
            assert release.wait(5)
            return super().fetch_quotes(symbols)

    source = SlowSource(PETR4="42")
    live = LiveQuotes(source, Clock())
    with ThreadPoolExecutor(5) as pool:
        first = pool.submit(live.get, ["PETR4"])
        assert started.wait(5)
        others = [pool.submit(live.get, ["PETR4"]) for _ in range(4)]
        release.set()
        assert all(f.result(5)["PETR4"].price == 42 for f in [first, *others])
    assert len(source.calls) == 1


def test_a_failing_source_rests_and_the_last_price_stays_for_an_hour():
    source, clock = FakeSource(PETR4="42"), Clock()
    live = LiveQuotes(source, clock)
    live.get(["PETR4"])
    source.error = RuntimeError("fora do ar")
    clock.advance(minutes=2)
    assert live.get(["PETR4"])["PETR4"].at == brasilia(11, 40)
    live.get(["PETR4", "BOVA11"])
    assert len(source.calls) == 2  # a segunda pergunta não chegou à fonte
    clock.advance(minutes=60)
    assert live.get(["PETR4"]) == {}


@pytest.mark.parametrize(
    ("now", "is_open", "refresh_at"),
    [
        (brasilia(9), False, brasilia(10, 15)),
        (brasilia(10, 5), True, brasilia(10, 15)),
        (brasilia(12), True, brasilia(12, 1)),
        # O fim do pregão ainda chega, com atraso.
        (brasilia(18, 20), False, brasilia(18, 21)),
        # Depois do último pregão do ano, só em 04/01/2027.
        (brasilia(19), False, datetime(2027, 1, 4, 13, 15, tzinfo=timezone.utc)),
        (brasilia(12, day=27), False, brasilia(10, 15, day=28)),
    ],
)
def test_when_to_ask_again(now, is_open, refresh_at):
    live = LiveQuotes(FakeSource(), Clock(now))
    assert (live.is_open(), now + live.next_refresh()) == (is_open, refresh_at)


def test_with_the_market_closed_the_price_is_kept_longer():
    source, clock = FakeSource(PETR4="42"), Clock(brasilia(20))
    live = LiveQuotes(source, clock)
    live.get(["PETR4"])
    clock.advance(minutes=29)
    live.get(["PETR4"])
    assert len(source.calls) == 1


# Resposta


class FakeAssets:
    def __init__(self):
        self.asked = []

    def find_by_symbols(self, _market, symbols):
        self.asked.append(list(symbols))
        return [{"id": 1, "symbol": s} for s in symbols if s in ("PETR4", "BOVA11")]


class FakeCloses:
    def last(self, _market, assets):
        return {a["symbol"]: Quote(D("41.63"), date(2026, 12, 29)) for a in assets}


def current(source, clock=None, assets=None):
    clock = clock or Clock()
    database = (assets or FakeAssets(), FakeCloses())
    return CurrentQuotes(LiveQuotes(source, clock), lambda: database, now=clock.now)


def test_delayed_price_with_the_change_of_the_day():
    answer = current(FakeSource(PETR4="42")).get(["PETR4"])
    (quote,) = answer.quotes
    assert (answer.market_open, answer.delay_minutes) == (True, 15)
    assert answer.refresh_in_seconds == 60
    assert (quote.kind, quote.source, quote.price, quote.change_pct) == ("delayed", "yahoo", 42, 5)
    assert (quote.traded_at, quote.trade_date) == (brasilia(11, 40), date(2026, 12, 30))


def test_no_change_while_the_last_trade_is_from_another_day():
    (quote,) = current(FakeSource(PETR4="42"), Clock(brasilia(9, day=31))).get(["PETR4"]).quotes
    assert (quote.price, quote.change_pct, quote.previous_close) == (42, None, None)


def test_without_the_source_the_last_close_comes_and_says_so():
    source = FakeSource()
    source.error = MarketDataError("HTTP 429")
    (quote,) = current(source).get(["PETR4"]).quotes
    assert (quote.kind, quote.source, quote.price) == ("close", "stored", 41.63)
    assert (quote.trade_date, quote.traded_at, quote.change_pct) == (date(2026, 12, 29), None, None)


def test_only_registered_assets_reach_the_source():
    source = FakeSource(PETR4="42", XXXX99="1")
    answer = current(source).get(["XXXX99", "PETR4", "PETR4"])
    assert [q.symbol for q in answer.quotes] == ["PETR4"]
    assert source.calls == [["PETR4"]]


def test_the_database_is_not_opened_for_what_is_in_memory():
    assets = FakeAssets()
    quotes = current(FakeSource(PETR4="42"), assets=assets)
    quotes.get(["PETR4"])
    quotes.get(["PETR4"])
    assert assets.asked == [["PETR4"]]


class QuotesEndpointTests(ApiTestBase):
    def test_needs_a_session(self):
        from fastapi.testclient import TestClient

        self.assertEqual(TestClient(self.app).get("/api/v1/quotes?symbols=PETR4").status_code, 401)

    def test_answer_and_limits(self):
        from app.controllers.deps import get_current_quotes

        client, _, _ = self._authed_client([])
        self.app.dependency_overrides[get_current_quotes] = lambda: current(FakeSource(PETR4="42"))
        body = client.get("/api/v1/quotes?symbols=petr4").json()
        self.assertEqual(body["quotes"][0]["price"], 42)
        too_many = ",".join(f"TEST{n}" for n in range(41))
        for symbols in ("", "PETR4,", "../etc", "PETR4&x", too_many):
            response = client.get("/api/v1/quotes", params={"symbols": symbols})
            self.assertEqual(response.status_code, 422, symbols)
