"""Which notices reach the bell, in which order and with which words."""

from datetime import date, datetime, timezone
from decimal import Decimal as D

import pytest
from postgrest.exceptions import APIError
from test_income import payout
from test_portfolio_service import (
    FakeAssets,
    FakeBars,
    FakeBenchmarks,
    FakePayouts,
    FakePortfolios,
    buy,
)
from test_wealth import Book, paper

from app.portfolio.off_exchange import OffExchangeClass
from app.services.asset_forecasts import AssetForecasts
from app.services.notifications_service import NotificationsService
from app.services.portfolio_service import PortfolioService

NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
MISSING = APIError({"code": "PGRST205", "message": "x"})


class Reads:
    def __init__(self, *keys):
        self.keys = set(keys)

    def read_keys(self):
        return self.keys

    def mark_read(self, keys):
        self.keys |= set(keys)


class Orders:
    def __init__(self, *rows):
        self.rows = rows

    def awaiting_answer(self):
        return self.rows


class News:
    def __init__(self, *rows):
        self.rows = rows

    def published_between(self, _market, symbols, _start, _end):
        return [row for row in self.rows if row["symbols"] & set(symbols)]


class Forecasts:
    def __init__(self, missed=(), risk=(), error=None):
        self.missed, self.risk, self.error = missed, risk, error

    def missed_ranges(self, _ids, _start, _until):
        if self.error:
            raise self.error
        return list(self.missed)

    def since(self, _ids, _start, _horizon):
        return list(self.risk)


def order(number, day, symbol="WEGE3"):
    return {
        "id": f"o{number}",
        "confirmed_at": f"2026-12-{day}T15:00:00+00:00",
        "asset": {"symbol": symbol},
    }


def fact(number, day, *symbols, filing_type="material_fact"):
    return {
        "id": number,
        "filing_type": filing_type,
        "published_at": f"2026-12-{day:02d}T22:00:00+00:00",
        "symbols": set(symbols),
    }


def missed(day, horizon=21, realized=-0.2, asset_id=1):
    return {
        "asset_id": asset_id,
        "target_date": f"2026-12-{day}",
        "horizon_sessions": horizon,
        "origin_close": 40.0,
        "return_q10": -0.1053605,
        "return_q90": 0.1823216,
        "range_is_fallback": True,
        "outcome": {"in_range": False, "realized_return": realized},
    }


def risk(day, volatility, asset_id=1):
    return {
        "asset_id": asset_id,
        "origin_date": f"2026-12-{day}",
        "horizon_sessions": 21,
        "volatility": volatility,
        "usual_volatility": 0.30,
        "volatility_is_fallback": True,
    }


def bell(
    *moves, reads=None, orders=(), news=(), forecasts=None, payouts=None, papers=(), portfolios=None
):
    portfolios = portfolios or FakePortfolios(*moves)
    ranges = AssetForecasts(forecasts or Forecasts())
    service = PortfolioService(
        portfolios, FakeAssets(), FakeBars(), FakeBenchmarks(), ranges,
        FakePayouts(payouts or {}), now=NOW,
    )  # fmt: skip
    books = {OffExchangeClass.FIXED_INCOME: lambda _id: Book(list(papers))}
    return NotificationsService(
        reads or Reads(), service, Orders(*orders), News(*news), ranges, books, now=NOW
    )


def text(item):
    return "".join(
        p if isinstance(p, str) else f"<{getattr(p, 'money', None) or p.units:g}>"
        for p in item.detail
    )


HELD = (buy(1, 1, "75", "40"), buy(2, 1, "10", "100"))  # WEGE3 é 75% do aplicado


def test_nothing_to_tell():
    answer = bell(*HELD).current()
    assert (answer.items, answer.unread_count, answer.omitted_count) == ([], 0, 0)
    empty = bell()
    assert empty.current().items == []


def test_reading_lasts_until_the_subject_changes():
    reads = Reads("rule_change:2027-01-regra@2026-12-31")
    first = bell(*HELD, reads=reads, news=[fact(1, 28, "WEGE3")])
    (item,) = first.current().items
    assert (item.is_read, first.current().unread_count) == (False, 1)
    assert "WEGE3" not in item.key

    first.mark_read([item.key])
    answer = first.current()
    assert (answer.items[0].is_read, answer.unread_count) == (True, 0)
    assert answer.read_rule_changes == ["rule_change:2027-01-regra@2026-12-31"]

    news = [fact(1, 28, "WEGE3"), fact(2, 29, "WEGE3")]
    (again,) = bell(*HELD, reads=reads, news=news).current().items
    assert not again.is_read
    assert again.title == "WEGE3 publicou 2 fatos relevantes"


def test_only_official_documents_of_what_is_held():
    news = [
        fact(1, 28, "WEGE3", "PETR4"),
        fact(2, 28, "WEGE3", filing_type="notice"),
        fact(3, 28, "WEGE3", filing_type=None),
        fact(4, 28, "PETR4"),
    ]
    (item,) = bell(*HELD, news=news).current().items
    assert item.title == "WEGE3 publicou um fato relevante"
    assert (
        text(item)
        == "WEGE3 é 75% do que você aplicou na bolsa; o documento oficial conta o que muda."
    )
    assert (item.target.screen, item.target.symbol) == ("asset_news", "WEGE3")


def test_what_happened_before_the_purchase_is_not_told():
    late = bell(buy(1, 29, "10", "40"), news=[fact(1, 28, "WEGE3")],
                forecasts=Forecasts([missed(28)], [risk(18, 0.3), risk(28, 0.5)]))  # fmt: skip
    assert late.current().items == []


def test_payouts_of_the_same_day_come_together():
    payouts = {
        1: [
            payout("jcp", "1", date(2026, 12, 10), date(2026, 12, 28), net="0.825"),
            payout("dividend", "1", date(2026, 12, 10), date(2026, 12, 28)),
            payout("dividend", "2", date(2026, 11, 10), date(2026, 11, 28)),  # antigo
            payout("jcp", "2", date(2026, 12, 21), date(2027, 1, 15), "announced", net="1.65")
            | {"approved_on": date(2026, 12, 18)},
            payout("dividend", "9", date(2026, 12, 5), None, "announced")
            | {"approved_on": date(2026, 12, 2)},  # anunciado há mais de 14 dias
        ]
    }
    announced, paid = sorted(bell(*HELD, payouts=payouts).current().items, key=lambda i: i.date)
    assert (paid.title, text(paid)) == (
        "WEGE3 pagou proventos",
        "Valor calculado para a sua posição: <136.88>, em 28/12.",
    )
    assert (announced.title, text(announced)) == (
        "WEGE3 anunciou JCP",
        "Você deve receber <123.75> em 15/01.",
    )
    assert announced.date == date(2026, 12, 18)


def test_orders_ask_once_and_not_on_the_day_they_were_prepared():
    assert bell(orders=[order(1, 30)]).current().items == []
    (one,) = bell(orders=[order(1, 28), order(2, 30)]).current().items
    assert one.title == "Você executou a ordem de WEGE3?"
    assert (one.importance, one.target.screen, one.target.order_id) == ("high", "order", "o1")
    (many,) = bell(orders=[order(1, 28), order(2, 29)]).current().items
    assert (many.title, many.target.screen) == ("2 ordens esperam sua resposta", "orders")


def test_difference_with_what_b3_informed():
    portfolios = FakePortfolios(*HELD)
    portfolios.batches = [
        {"id": "b", "periods": [], "snapshot_date": "2026-12-29", "created_at": "1"}
    ]
    portfolios.reported = {
        "b": [{"asset_id": 1, "quantity": D(80)}, {"asset_id": 2, "quantity": D(10)}]
    }
    (item,) = bell(portfolios=portfolios).current().items
    assert item.title == "A quantidade de WEGE3 não bate"
    assert text(item) == "Sua carteira soma <75> e a B3 informou <80> em 29/12."


def test_maturity_is_told_a_month_and_a_week_before():
    def current(*days):
        papers = [paper(f"CDB{d}", maturity=d, name="CDB Exemplo") for d in days]
        return bell(*HELD, papers=papers).current().items

    assert current(date(2027, 1, 30), date(2026, 12, 29), None) == []
    (month,), (week,) = current(date(2027, 1, 20)), current(date(2027, 1, 5))
    assert (month.importance, week.importance) == ("medium", "high")
    assert (month.date, week.date) == (date(2026, 12, 21), date(2026, 12, 29))
    assert week.title == "CDB Exemplo vence em 05/01"
    assert month.key != week.key


def test_signals_tell_the_latest_missed_range_and_the_change_of_risk_that_lasts():
    forecasts = Forecasts(
        [missed(21, 5), missed(28, 21)],
        [
            *(risk(18, 0.3), risk(21, 0.45), risk(22, 0.46)),
            # KNCR11 subiu e voltou ao normal: não há o que dizer.
            *(risk(18, 0.3, 2), risk(21, 0.45, 2), risk(22, 0.3, 2)),
        ],
    )
    fell, riskier = bell(*HELD, forecasts=forecasts).current().items
    assert fell.title == "WEGE3 ficou abaixo da faixa histórica"
    assert text(fell) == (
        "WEGE3 é 75% do que você aplicou na bolsa; fechou em R$ 32,75, e a faixa de 1 mês ia a "
        "partir de R$ 36,00."
    )
    assert (riskier.title, riskier.date) == ("O risco de WEGE3 subiu", date(2026, 12, 21))


def test_risk_that_was_already_high_is_not_news():
    forecasts = Forecasts(risk=[risk(18, 0.45), risk(21, 0.45), risk(22, 0.44)])
    assert bell(*HELD, forecasts=forecasts).current().items == []


def test_important_first_and_at_most_five_a_day():
    payouts = {
        1: [
            payout("dividend", "1", date(2026, 12, 28), date(2027, 1, day), "announced")
            for day in range(10, 17)
        ]
    }
    answer = bell(
        *HELD, payouts=payouts, orders=[order(1, 20)], forecasts=Forecasts([missed(29)])
    ).current()
    assert [item.kind for item in answer.items] == [
        "order_answer",
        *["payout_announced"] * 5,
        "out_of_range",
    ]
    assert (answer.unread_count, answer.omitted_count) == (7, 2)


def test_a_missing_table_silences_only_its_own_subject():
    answer = bell(*HELD, news=[fact(1, 28, "WEGE3")], forecasts=Forecasts(error=MISSING)).current()
    assert [item.kind for item in answer.items] == ["material_fact"]
    with pytest.raises(APIError):
        bell(*HELD, forecasts=Forecasts(error=APIError({"code": "42501"}))).current()


def test_no_notice_tells_what_to_do_with_the_money():
    forecasts = Forecasts([missed(28), missed(28, realized=0.3, asset_id=2)], [risk(18, 0.3), risk(22, 0.5)])  # fmt: skip
    items = bell(*HELD, forecasts=forecasts, news=[fact(1, 28, "WEGE3")]).current().items
    assert len(items) == 4
    for item in items:
        words = f"{item.title} {text(item)}".lower()
        assert not any(w in words for w in ("compre", "venda", "aproveite", "urgente", "!"))
