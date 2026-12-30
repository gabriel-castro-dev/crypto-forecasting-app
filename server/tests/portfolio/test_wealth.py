"""The answer of ``/wealth``, with in-memory repositories and invented numbers."""

from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal as D

import pytest
from postgrest.exceptions import APIError
from test_income import payout
from test_portfolio_service import (
    REGISTRY,
    FakeAssets,
    FakeBenchmarks,
    FakePayouts,
    FakePortfolios,
)

from app.portfolio.models import Transaction, TransactionKind, TransactionSource
from app.portfolio.off_exchange import (
    OffExchangeClass,
    OffExchangeDay,
    OffExchangePosition,
    ValueBasis,
)
from app.portfolio.wealth import month_ends
from app.services.asset_forecasts import AssetForecasts
from app.services.portfolio_service import PortfolioError, PortfolioService
from app.services.wealth_service import WealthService

NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
MISSING = APIError({"code": "PGRST205", "message": "x"})


class Bars:
    def __init__(self, **series):
        ids = {a["symbol"]: a["id"] for a in REGISTRY}
        self.series = {ids[symbol]: rows for symbol, rows in series.items()}

    def closes_by_asset(self, ids, start):
        return {
            i: [(d, c, c) for d, c in rows if d >= start]
            for i, rows in self.series.items()
            if i in ids
        }


class Forecasts:
    """WEGE3 de -10% a +20% em um mês, a partir de 29/12."""

    def __init__(self, error=None, origin="2026-12-29"):
        self.error, self.origin = error, origin

    def latest(self, ids):
        if self.error:
            raise self.error
        return [
            {
                "asset_id": 1,
                "origin_date": self.origin,
                "origin_close": 88.0,  # antes de um desdobramento: só a proporção vale
                "target_date": "2027-01-28",
                "horizon_sessions": 21,
                "return_q10": -0.1053605,
                "return_q50": 0.0,
                "return_q90": 0.1823216,
                "range_is_fallback": True,
                "volatility": 0.3,
                "usual_volatility": 0.3,
                "volatility_is_fallback": True,
                "relative_percentile": None,
                "model_version": "v",
            }
            for i in ids
            if i == 1
        ]


class Benchmarks(FakeBenchmarks):
    def query(self, _code, limit):
        assert limit == 1
        return [{"value": 0.05}]


class Book:
    def __init__(self, positions, history=None):
        self._positions, self._history = positions, history or {}

    def positions(self, _today):
        return self._positions

    def history(self, days):
        rows, last = [], D(0)
        for day in days:
            value, flow = self._history.get(f"{day:%Y-%m}", (last, 0))
            rows.append(OffExchangeDay(day, D(value), D(flow)))
            last = D(value)
        return rows


def paper(key="CDB1", value="1010", invested="1000", **extra):
    values = {
        "asset_class": OffExchangeClass.FIXED_INCOME,
        "name": "CDB Banco Exemplo",
        "value_date": date(2026, 12, 30),
        "basis": ValueBasis.ESTIMATED,
    }
    return OffExchangePosition(key=key, value=D(value), invested=D(invested), **values | extra)


def fund(value="500"):
    return paper(
        "00000000000100", value, "450", asset_class=OffExchangeClass.FUND, name="Fundo Exemplo",
        basis=ValueBasis.REPORTED, value_date=date(2026, 12, 28),
    )  # fmt: skip


def move(asset_id, day, quantity, price=None, kind="buy"):
    return Transaction(
        asset_id=asset_id,
        kind=TransactionKind(kind),
        trade_date=day,
        quantity=D(quantity),
        price=None if price is None else D(price),
    )


WEGE = [
    (date(2026, 10, 30), 40.0),
    (date(2026, 11, 30), 42.0),
    (date(2026, 12, 29), 44.0),
]


def wealth(*moves, books=None, payouts=None, forecasts=None, months=3, kind="real", **series):
    portfolios = FakePortfolios(*moves)
    portfolios.portfolios = [{"id": "p", "kind": kind, "name": "Longo prazo"}]
    benchmarks, series = Benchmarks(), series or {"WEGE3": WEGE}
    ranges = AssetForecasts(forecasts or Forecasts())
    service = PortfolioService(
        portfolios, FakeAssets(), Bars(**series), benchmarks, ranges,
        payouts and FakePayouts(payouts), now=NOW,
    )  # fmt: skip
    books = {name: (lambda _id, book=book: book) for name, book in (books or {}).items()}
    return WealthService(service, ranges, benchmarks, books, now=NOW).wealth("p", months)


BUY = move(1, date(2026, 10, 15), "100", "38")


def test_month_ends_cross_the_year():
    assert month_ends(date(2026, 2, 10), 3) == [
        date(2025, 11, 30),
        date(2025, 12, 31),
        date(2026, 1, 31),
        date(2026, 2, 10),
    ]


def test_classes_and_total_join_every_book():
    books = {
        OffExchangeClass.FIXED_INCOME: Book([paper()]),
        OffExchangeClass.FUND: Book([fund()]),
    }
    answer = wealth(BUY, books=books)
    assert (answer.name, answer.total, answer.invested) == ("Longo prazo", 5910, 5250)
    assert (answer.result, answer.result_pct) == (660, 12.57)
    assert [(c.asset_class, c.value, c.weight_pct, c.result) for c in answer.classes] == [
        ("stock", 4400, 74.45, 600),
        ("fixed_income", 1010, 17.09, 10),
        ("fund", 500, 8.46, 50),
    ]
    assert [c.is_estimated for c in answer.classes] == [False, True, False]
    assert (answer.value_date, answer.oldest_value_date) == (date(2026, 12, 30), date(2026, 12, 28))
    assert answer.unavailable_classes == []


def test_months_close_the_account():
    """Conta feita à mão.

    Out: compra 100 a 38 (3.800); fecha a 40 → 4.000, resultado 200.
    Nov: fecha a 42 → 4.200, resultado 200.
    Dez: vende 50 a 43 (2.150); restam 50 a 44 → 2.200. 2.200 − 4.200 + 2.150 = 150.
    """
    sale = move(1, date(2026, 12, 10), "50", "43", kind="sell")
    answer = wealth(BUY, sale)
    assert [(m.month, m.previous_value, m.contributions, m.result, m.value) for m in answer.months] == [
        ("2026-10", 0, 3800, 200, 4000),
        ("2026-11", 4000, 0, 200, 4200),
        ("2026-12", 4200, -2150, 150, 2200),
    ]  # fmt: skip
    assert [m.is_partial for m in answer.months] == [False, False, True]
    assert answer.months[-1].until == date(2026, 12, 30)


def test_months_include_fixed_income_and_end_on_the_total():
    history = {"2026-11": ("1000", "1000"), "2026-12": ("1009", "0")}
    answer = wealth(BUY, books={OffExchangeClass.FIXED_INCOME: Book([paper()], history)})
    november, december = answer.months[-2:]
    assert (november.contributions, november.value) == (1000, 5200)
    assert december.value == answer.total == 5410
    assert december.result == 210


def test_older_portfolio_starts_from_what_it_was_worth():
    answer = wealth(BUY, months=1)
    (december,) = answer.months
    assert (december.previous_value, december.contributions, december.result) == (4200, 0, 200)


def test_an_asset_without_price_is_told_and_is_not_a_fall():
    answer = wealth(BUY, move(3, date(2026, 11, 10), "10", "50"))
    assert (answer.total, answer.invested, answer.result) == (4400, 3800, 600)
    (item,) = answer.incomplete
    assert (item.key, item.reason, item.invested) == ("AXIA3", "no_price", 500)
    assert [m.contributions for m in answer.months] == [3800, 0, 0]
    assert answer.history_left_out == ["AXIA3"]


def test_position_that_the_purchases_explain_is_not_an_informed_one():
    informed = replace(
        move(1, date(2026, 12, 29), "100", kind="initial_position"),
        source=TransactionSource.POSITION,
    )
    answer = wealth(move(1, date(2026, 12, 10), "100", "38"), informed)
    assert not any(month.has_informed_positions for month in answer.months)


def test_position_informed_before_the_first_price_is_neither_gain_nor_loss():
    series = {"AXIA3": [(date(2026, 12, 22), 50.0), (date(2026, 12, 29), 52.0)]}
    informed = move(3, date(2026, 11, 10), "10", kind="initial_position")
    answer = wealth(informed, **series)
    november, december = answer.months
    assert (november.contributions, november.result, november.value) == (500, 0, 500)
    assert november.is_estimated and november.has_informed_positions
    assert (december.contributions, december.result, december.is_estimated) == (0, 20, False)
    assert answer.result is None
    assert answer.incomplete[0].reason == "no_cost"


def test_a_split_is_not_a_result():
    series = {"WEGE3": [(date(2026, 10, 30), 20.0), (date(2026, 11, 30), 20.0), (date(2026, 12, 29), 20.0)]}  # fmt: skip
    buy, split = move(1, date(2026, 10, 30), "100", "40"), move(1, date(2026, 12, 1), "100", kind="split")  # fmt: skip
    answer = wealth(buy, split, **series)
    assert [m.value for m in answer.months] == [4000, 4000, 4000]
    assert [m.result for m in answer.months] == [0, 0, 0]


def test_payouts_are_told_apart_from_the_account():
    row = payout("dividend", "1", date(2026, 11, 3), date(2026, 11, 20))
    answer = wealth(BUY, payouts={1: [row]})
    assert [m.income for m in answer.months] == [0, 100, 0]
    assert answer.months[1].result == 200
    assert [m.earned for m in answer.months] == [m.result + m.income for m in answer.months]
    year = answer.year
    assert (year.year, year.first_month, year.income) == (2026, "2026-10", 100)
    assert year.previous_value + year.contributions + year.earned - year.income == year.value
    assert year.value == answer.total


def test_projection_of_one_asset_is_its_range_and_says_what_it_covers():
    answer = wealth(BUY, books={OffExchangeClass.FUND: Book([fund("4400")])})
    (month,) = answer.projections
    assert (month.horizon_months, month.target_date) == (1, date(2027, 1, 28))
    assert (month.confidence_pct, month.uses_historical_ranges) == (80, True)
    assert (month.covered_value, month.covered_pct) == (4400, 50)
    assert (month.lower, month.middle, month.upper) == (3960, 4400, 5280)
    assert (month.lower_change, month.upper_change) == (-440, 880)
    assert (month.lower_change_pct, month.upper_change_pct) == (-10, 20)
    assert month.represents_portfolio
    assert [(i.key, i.reason) for i in month.left_out] == [("00000000000100", "no_forecast")]


def test_fixed_income_earns_its_rate_or_the_cdi():
    papers = [
        paper("CDI", "10000"),
        paper("PRE", "10000", annual_rate=D("0.12")),
        paper("VENCE", "10000", annual_rate=D("0.12"), maturity=date(2026, 12, 30)),
        paper("SEM", "10000", basis=ValueBasis.COST),
    ]
    one, three = wealth(books={OffExchangeClass.FIXED_INCOME: Book(papers)}).projections
    # CDI de 0,05% ao dia em 21 sessões: 1,0555%. 12% ao ano: 0,9489%. A vencida não rende.
    assert one.lower == one.middle == one.upper == 30200
    assert three.middle == 30600
    assert one.covered_pct == 75
    assert [(i.key, i.reason) for i in one.left_out] == [("SEM", "no_rate")]


@pytest.mark.parametrize("forecasts", [Forecasts(MISSING), Forecasts(origin="2026-11-01")])
def test_without_current_forecasts_there_is_no_projection(forecasts):
    answer = wealth(BUY, forecasts=forecasts)
    assert answer.total == 4400 and answer.projections == []


def test_a_class_without_table_or_reader_does_not_take_the_rest_down():
    class NoTable:
        def positions(self, _today):
            raise MISSING

    answer = wealth(BUY, books={OffExchangeClass.FUND: NoTable()})
    assert answer.total == 4400
    assert answer.unavailable_classes == ["fixed_income", "fund"]


def test_empty_and_simulated_portfolios():
    empty = wealth()
    assert (empty.total, empty.classes, empty.months, empty.projections) == (0, [], [], [])
    assert (empty.value_date, empty.result) == (None, None)
    with pytest.raises(PortfolioError, match="carteira real"):
        wealth(BUY, kind="simulated")
