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

from app.portfolio.off_exchange import OffExchangeClass, ValueBasis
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
    def __init__(self, *rows, headlines=()):
        self.rows, self.headlines = rows, headlines

    def recent_headlines(self, _market, start, _limit):
        return [row for row in self.headlines if row["published_at"] >= start.isoformat()]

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
        "portfolio_id": "p",
        "side": "buy",
        "quantity": D(20),
        "limit_price": D("43.80"),
        "asset": {"symbol": symbol, "asset_class": "stock"},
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
    *moves,
    reads=None,
    orders=(),
    news=(),
    forecasts=None,
    payouts=None,
    papers=(),
    portfolios=None,
    headlines=(),
):
    portfolios = portfolios or FakePortfolios(*moves)
    ranges = AssetForecasts(forecasts or Forecasts())
    service = PortfolioService(
        portfolios, FakeAssets(), FakeBars(), FakeBenchmarks(), ranges,
        FakePayouts(payouts or {}), now=NOW,
    )  # fmt: skip
    books = {OffExchangeClass.FIXED_INCOME: lambda _id: Book(list(papers))}
    return NotificationsService(
        reads or Reads(),
        service,
        Orders(*orders),
        News(*news, headlines=headlines),
        ranges,
        books,
        now=NOW,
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
        "Valor calculado para a sua posição: <136.88>, em 28/12, já sem o imposto.",
    )
    assert (announced.title, text(announced)) == (
        "WEGE3 anunciou JCP",
        "Você deve receber <123.75> em 15/01, já sem o imposto.",
    )
    assert (announced.date, announced.event_date) == (date(2026, 12, 18), date(2027, 1, 15))
    assert (announced.label, announced.asset_class) == ("WEGE3", "stock")


def test_orders_ask_once_and_not_on_the_day_they_were_prepared():
    assert bell(orders=[order(1, 30)]).current().items == []
    (one,) = bell(orders=[order(1, 28), order(2, 30)]).current().items
    assert one.title == "Você executou a ordem de WEGE3?"
    assert (one.importance, one.target.screen, one.target.order_id) == ("high", "order", "o1")
    assert text(one) == (
        "Compra de <20> WEGE3 por até R$ 43,80, preparada em 28/12. "
        "Sua carteira só muda depois que você responder."
    )
    assert (one.label, one.symbol, one.asset_class) == ("WEGE3", "WEGE3", "stock")
    (many,) = bell(orders=[order(1, 28), order(2, 29)]).current().items
    assert (many.title, many.target.screen) == ("2 ordens esperam sua resposta", "orders")
    mixed = bell(orders=[order(1, 28), order(2, 29, "KNCR11")]).current().items[0]
    assert (mixed.label, mixed.symbol, mixed.target.portfolio_id) == ("Ordens", None, "p")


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
    assert (item.label, item.asset_class, item.target.portfolio_id) == ("WEGE3", "stock", "p")


def test_maturity_is_told_a_month_and_a_week_before():
    def current(*days):
        papers = [paper(f"CDB{d}", maturity=d, name="CDB Exemplo") for d in days]
        return bell(*HELD, papers=papers).current().items

    assert current(date(2027, 1, 30), date(2026, 12, 29), None) == []
    (month,), (week,) = current(date(2027, 1, 20)), current(date(2027, 1, 5))
    assert (month.importance, week.importance) == ("medium", "high")
    assert (month.date, week.date) == (date(2026, 12, 21), date(2026, 12, 29))
    assert week.title == "CDB Exemplo vence em 6 dias"
    # O site abre a ficha deste papel.
    assert (week.target.screen, week.target.symbol) == ("fixed_income", "CDB2027-01-05")
    assert (week.event_date, week.asset_class) == (date(2027, 1, 5), "fixed_income")
    assert text(week).startswith("Vale <1010> hoje.")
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
    assert (riskier.title, riskier.date) == (
        "WEGE3 está oscilando mais que o normal",
        date(2026, 12, 21),
    )


def test_the_end_of_a_paper_tells_what_comes_back_and_its_tax():
    def told(**extra):
        ending = paper(maturity=date(2027, 1, 22), name="LCI Banco Exemplo", **extra)
        (item,) = bell(papers=[ending]).current().items
        return item.title, text(item)

    assert told(maturity_value=D("8690"), maturity_tax=D(0)) == (
        "LCI Banco Exemplo vence em 23 dias",
        "Cerca de <8690> voltam para a sua conta, sem imposto de renda.",
    )
    assert (
        "<8600> voltam para a sua conta, já sem"
        in told(maturity_value=D("8690"), maturity_tax=D(90))[1]
    )
    assert "antes do imposto" in told(maturity_value=D("8690"))[1]


def test_rates_to_inform_are_one_notice():
    def missing(*names):
        papers = [paper(n, name=n, basis=ValueBasis.COST, needs_rate=True) for n in names]
        (item,) = bell(papers=papers).current().items
        return item

    two = missing("CDB Vale Verde", "LIG Banco Serrano")
    assert (two.kind, two.title, two.label) == ("missing_rate", "Falta a taxa de 2 papéis", "Taxa")
    assert text(two) == (
        "CDB Vale Verde e LIG Banco Serrano contam pelo valor aplicado até você informar."
    )
    assert (two.asset_class, two.target.screen) == ("fixed_income", "fixed_income")
    assert missing("CDB A").title == "Falta a taxa de CDB A"
    assert text(missing(*"ABCDE")).startswith("A, B e mais 3 contam")


def test_see_now_has_three_at_most_and_follows_the_home_screen():
    ending = paper("LCI", maturity=date(2027, 1, 22), maturity_value=D("8690"))
    unknown = paper("CDB", basis=ValueBasis.COST, needs_rate=True)
    riskier = Forecasts(risk=[risk(18, 0.3), risk(22, 0.5), risk(18, 0.3, 2), risk(22, 0.5, 2)])

    def kinds(reads=None, **options):
        answer = bell(*HELD, reads=reads, forecasts=riskier, **options).current()
        by_key = {item.key: item for item in answer.items}
        return [by_key[key].kind for key in answer.see_now], answer

    everything = {"orders": [order(1, 28)], "papers": [unknown, ending]}
    assert kinds(**everything)[0] == ["order_answer", "maturity", "missing_rate"]
    # Sobra lugar para um só: a oscilação do ativo de maior peso.
    found, answer = kinds(papers=[ending])
    assert found == ["maturity", "risk_change"]
    assert next(i for i in answer.items if i.key == answer.see_now[1]).symbol == "WEGE3"
    # Lido, o que só informa sai; o que tem data fica.
    assert kinds(Reads(*answer.see_now), papers=[ending])[0] == ["maturity", "risk_change"]
    assert kinds(Reads(*(i.key for i in answer.items)), papers=[ending])[0] == ["maturity"]


def test_see_now_is_never_left_out_by_the_limit_of_the_day():
    papers = [paper(f"P{i}", maturity=date(2027, 1, 22)) for i in range(7)]
    answer = bell(papers=papers).current()
    assert set(answer.see_now) <= {item.key for item in answer.items}
    assert len(answer.see_now) == 3


def headline(number, title, *symbols, day=29, source="infomoney"):
    return {
        "id": number,
        "source": source,
        "title": title,
        "url": f"https://www.infomoney.com.br/{number}",
        "published_at": f"2026-12-{day:02d}T15:00:00+00:00",
        "symbols": set(symbols),
    }


def test_headline_about_what_is_held_goes_to_the_newspaper():
    news = [
        headline(1, "WEG amplia fábrica de motores", "WEGE3"),
        headline(2, "Fábrica de motores da WEG será ampliada", "WEGE3", source="valor"),
        headline(3, "Petrobras corta produção", "PETR4"),
    ]
    (item,) = bell(*HELD, headlines=news).current().items
    assert (item.kind, item.title, item.source_name) == (
        "news", "WEG amplia fábrica de motores", "InfoMoney",
    )  # fmt: skip
    assert text(item) == "WEGE3 é 75% do que você aplicou na bolsa. Também saiu em Valor."
    assert (item.label, item.asset_class, item.importance) == ("WEGE3", "stock", "low")
    assert (item.target.screen, item.target.url) == (
        "external", "https://www.infomoney.com.br/1",
    )  # fmt: skip


def test_who_has_no_share_still_hears_about_rates():
    news = [
        headline(1, "Copom mantém Selic em 15% ao ano"),
        headline(2, "Copom mantém a Selic em 15%", source="agencia-brasil"),
        headline(3, "Ibovespa fecha em alta de 1%"),
        headline(4, "Ibovespa fecha em alta com exterior", source="valor"),
    ]
    (item,) = bell(headlines=news).current().items
    assert (item.label, item.symbol, item.title) == (
        "Juros", None, "Copom mantém Selic em 15% ao ano",
    )  # fmt: skip
    assert {i.label for i in bell(*HELD, headlines=news).current().items} == {"Juros", "Bolsa"}
    nobody = FakePortfolios()
    nobody.portfolios = []
    assert bell(portfolios=nobody, headlines=news).current().items == []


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
