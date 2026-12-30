"""Offline tests of the current price: source, shared cache, endpoint and calendar."""

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from unittest.mock import patch

import httpx
import pytest
from test_api import ApiTestBase

from app.market_data.models import LiveQuote, MarketDataError
from app.market_data.providers.yahoo import YahooQuotes
from app.services.current_quotes import CurrentQuotes
from app.services.live_quotes import LiveQuotes
from app.services.previous_closes import PreviousCloses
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

    def fetch_past_closes(self, symbols):
        self.calls.append(list(symbols))
        if self.error:
            raise self.error
        days = [(date(2026, 12, 28), 41.0), (date(2026, 12, 29), 41.5), (date(2026, 12, 30), 42.0)]
        return {s: days for s in symbols if s in self.prices}


class Clock:
    def __init__(self, now=None):
        self.now = now or brasilia(12)

    def __call__(self):
        return self.now

    def advance(self, **delta):
        self.now += timedelta(**delta)


def yahoo(handler):
    return YahooQuotes(httpx.Client(transport=httpx.MockTransport(handler)))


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
    """PETR4 está no banco; BOVA11 ainda não."""

    before = None

    def last(self, _market, assets, before=None):
        self.before = before
        close = Quote(D("41.63"), date(2026, 12, 29))
        return {a["symbol"]: close for a in assets if a["symbol"] == "PETR4"}


def current(source, clock=None, assets=None, closes=None, is_on=True):
    clock = clock or Clock()
    database = (assets or FakeAssets(), closes or FakeCloses())
    live = LiveQuotes(source, clock) if is_on else None
    return CurrentQuotes(live, PreviousCloses(source, clock), lambda: database, now=clock.now)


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


def test_turned_off_only_closes_of_earlier_days_are_told():
    source, closes = FakeSource(PETR4="42", BOVA11="166", XXXX99="1"), FakeCloses()
    quotes = current(source, closes=closes, is_on=False)
    answer = quotes.get(["BOVA11", "PETR4", "XXXX99"])
    assert [(q.symbol, q.kind, q.price, q.trade_date, q.source) for q in answer.quotes] == [
        ("BOVA11", "close", 41.5, date(2026, 12, 29), "yahoo"),
        ("PETR4", "close", 41.63, date(2026, 12, 29), "stored"),
    ]
    assert {q.traded_at for q in answer.quotes} == {None}
    assert closes.before == date(2026, 12, 30)
    # Só o que falta no banco e está cadastrado chega à fonte, uma vez.
    quotes.get(["BOVA11", "PETR4"])
    assert source.calls == [["BOVA11"]]
    # Do meio-dia até as 8h do dia seguinte: o site não pergunta de minuto em minuto.
    assert (answer.delay_minutes, answer.refresh_in_seconds) == (None, 20 * 3600)


def test_the_partial_price_of_a_day_never_becomes_the_close_of_yesterday():
    clock = Clock(brasilia(23, 30))
    previous = PreviousCloses(FakeSource(PETR4="42"), clock)
    assert previous.get(["PETR4"])["PETR4"][-1][0] == date(2026, 12, 29)
    clock.advance(minutes=45)  # já é 31/12, com a leitura de ontem na memória
    assert previous.get(["PETR4"])["PETR4"][-1][0] == date(2026, 12, 29)


def test_without_the_source_an_asset_that_is_not_stored_is_left_out():
    source = FakeSource(BOVA11="166")
    source.error = MarketDataError("HTTP 429")
    assert current(source, is_on=False).get(["BOVA11"]).quotes == []


def test_yahoo_past_closes():
    def handler(request):
        assert request.url.params["range"] == "2y"
        # 28 e 29/12/2026, às 10h; e uma barra sem fechamento.
        days = [1798462800, 1798549200, 1798635600]
        return httpx.Response(
            200,
            json={
                "PETR4.SA": {"timestamp": days, "close": [41.63, 42.11, None]},
                "BOVA11.SA": {"timestamp": days, "close": [1]},
            },
        )

    assert yahoo(handler).fetch_past_closes(["PETR4", "BOVA11", "XXXX99"]) == {
        "PETR4": [(date(2026, 12, 28), 41.63), (date(2026, 12, 29), 42.11)]
    }


class QuotesEndpointTests(ApiTestBase):
    def test_needs_a_session(self):
        from fastapi.testclient import TestClient

        self.assertEqual(TestClient(self.app).get("/api/v1/quotes?symbols=PETR4").status_code, 401)

    def test_the_price_of_the_day_is_off_unless_configured(self):
        from app.controllers.deps import get_live_quotes
        from config import get_settings

        for value, is_on in (("", False), ("true", True)):
            env = {"SUPABASE_URL": "https://x.supabase.co"}
            env |= {"B3_PRICES_OF_THE_DAY": value} if value else {}
            with patch.dict(os.environ, env):
                get_settings.cache_clear()
                get_live_quotes.cache_clear()
                self.assertEqual(get_live_quotes() is not None, is_on)
        get_settings.cache_clear()
        get_live_quotes.cache_clear()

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
