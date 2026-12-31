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

from app.portfolio.fixed_income import CdiIndex
from app.portfolio.models import Transaction, TransactionKind, TransactionSource
from app.portfolio.off_exchange import (
    OffExchangeClass,
    OffExchangeDay,
    OffExchangePosition,
    ValueBasis,
)
from app.portfolio.wealth import index_growth, month_ends, same_money, to_cents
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


class Book:
    """``history`` by month: value at the end and what entered, on the 15th."""

    def __init__(self, positions, history=None):
        self._positions, self._history = positions, history or {}

    def idle(self, _start, _until):
        return []

    def unit_prices(self, _start):
        return {}

    def flows(self):
        return [(date.fromisoformat(f"{m}-15"), D(flow)) for m, (_, flow) in self._history.items()]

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


def wealth(
    *moves,
    books=None,
    benchmarks=None,
    payouts=None,
    forecasts=None,
    months=3,
    kind="real",
    **series,
):
    portfolios = FakePortfolios(*moves)
    portfolios.portfolios = [{"id": "p", "kind": kind, "name": "Longo prazo"}]
    benchmarks, series = benchmarks or FakeBenchmarks(), series or {"WEGE3": WEGE}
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
    assert not any(month.has_informed_positions for month in answer.months if month.exists)


def test_position_informed_before_the_first_price_is_neither_gain_nor_loss():
    series = {"AXIA3": [(date(2026, 12, 22), 50.0), (date(2026, 12, 29), 52.0)]}
    informed = move(3, date(2026, 11, 10), "10", kind="initial_position")
    answer = wealth(informed, **series)
    october, november, december = answer.months
    assert not october.exists and answer.started_on == date(2026, 11, 10)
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
    assert (empty.total, empty.classes, empty.projections, empty.upcoming) == (0, [], [], [])
    assert (empty.value_date, empty.result, empty.day, empty.year) == (None, None, None, None)
    assert [m.exists for m in empty.months] == [False] * 3 and empty.started_on is None
    with pytest.raises(PortfolioError, match="carteira real"):
        wealth(BUY, kind="simulated")


# Conta do ano


class Cdi:
    """1% em 31/12/2025, 10% em 29/12/2026 e nada no meio."""

    def history(self, _code, start):
        days = {"2025-12-31": 1.0, "2026-07-01": 0.0, "2026-12-29": 10.0}
        return [{"date": day, "value": value} for day, value in days.items() if day >= str(start)]


def year_of(*moves, **options):
    series = {"WEGE3": [(date(2025, 12, 30), 32.0), (date(2026, 12, 29), 44.0)]}
    return wealth(*moves, benchmarks=Cdi(), **options, **series)


def test_the_year_in_one_account_and_the_same_money_at_the_cdi():
    """Conta feita à mão.

    31/12: 100 a 32 = 3.200. Março: mais 50 a 35 = 1.750. Hoje: 150 a 44 = 6.600.
    Proventos de R$ 1 por ação em junho: 150. Rendeu 6.600 − 3.200 − 1.750 + 150 = 1.800.
    CDI: 3.200 × 1% = 32; (3.232 + 1.750 − 150) × 10% = 483,20.
    """
    moves = [move(1, date(2025, 12, 10), "100", "30"), move(1, date(2026, 3, 10), "50", "35")]
    paid = payout("dividend", "1", date(2026, 6, 1), date(2026, 6, 10))
    answer = year_of(*moves, payouts={1: [paid]})
    year = answer.year
    assert (year.start_date, year.previous_value) == (date(2025, 12, 31), 3200)
    assert (year.contributions, year.earned, year.income, year.value) == (1750, 1800, 150, 6600)
    assert (year.cdi.earned, year.cdi.difference) == (515.2, 1284.8)
    assert year.cdi.until == date(2026, 12, 30)
    # A tela pediu 3 meses; a conta é do ano inteiro.
    assert len(answer.months) == 3
    assert year.value == answer.total
    # Desde o começo: 3.000 em 2025 e 1.750 em 2026.
    assert answer.months[-1].contributions_total == 4750


def test_the_year_of_a_portfolio_that_began_in_it():
    answer = year_of(move(1, date(2026, 9, 10), "100", "40"), months=12)
    assert (answer.year.start_date, answer.year.previous_value) == (date(2026, 9, 10), 0)
    # 4.000 aplicados em setembro: 10% no fim do ano.
    assert (answer.year.earned, answer.year.cdi.earned) == (400, 400)
    assert [m.exists for m in answer.months] == [False] * 8 + [True] * 4
    assert answer.months[0].model_dump() == {
        "exists": False,
        "month": "2026-01",
        "until": date(2026, 1, 31),
    }


def test_the_bars_of_the_year_add_up_to_the_account():
    rows = [payout("dividend", "0.333", date(2026, m, 3), date(2026, m, 20)) for m in (10, 11, 12)]
    sale = move(1, date(2026, 12, 10), "33", "43.17", kind="sell")
    answer = wealth(BUY, sale, payouts={1: rows}, months=12)
    year = answer.year
    earned = sum(m.earned for m in answer.months if m.exists)
    assert round(earned, 2) == year.earned
    assert (
        round(year.previous_value + year.contributions + year.earned - year.income, 2) == year.value
    )
    assert year.value == answer.total


def test_an_emptied_portfolio_has_a_year_without_comparison():
    bought = move(1, date(2025, 11, 10), "10", "30")
    answer = year_of(bought, move(1, date(2025, 12, 10), "10", "31", kind="sell"))
    assert (answer.year.value, answer.year.earned, answer.year.cdi) == (0, 0, None)


def test_the_same_money_at_the_cdi_earns_from_the_day_it_enters():
    cdi = CdiIndex([(date(2027, 1, day), 1.0) for day in (4, 5, 6)])
    flows = [(date(2027, 1, 6), -500.0), (date(2027, 1, 5), 1000.0), (date(2026, 12, 1), 900.0)]
    days = [date(2026, 12, 31), date(2027, 1, 6), date(2027, 1, 7)]
    # 1.000 → 10; 2.010 → 20,10; 1.530,10 → 15,301.
    earned = same_money(1000, flows, cdi.growth, days)
    assert earned == pytest.approx([0, 30.1, 45.401])
    # Tirou mais do que o CDI teria: não fica devendo juros.
    emptied = same_money(1000, [(date(2027, 1, 5), -9000)], cdi.growth, days)
    assert emptied[-1] == pytest.approx(10)


def test_the_same_money_in_an_index_with_two_deposits():
    """Conta feita à mão.

    1.000 no fechamento de 100; vai a 110: rende 100. Entram 1.100 no dia 5: são 2.200 a 110.
    Cai a 99: perde 220. No sábado, dia 9, vale o fechamento da sexta.
    """
    closes = [(date(2027, 1, 4), 100.0), (date(2027, 1, 5), 110.0), (date(2027, 1, 8), 99.0)]
    moves = [(date(2027, 1, 4), 1000.0), (date(2027, 1, 5), 1100.0)]
    days = [date(2027, 1, 3), *(date(2027, 1, d) for d in (4, 5, 8, 9))]
    closes.insert(0, (date(2026, 12, 30), 100.0))
    earned = same_money(0, moves, index_growth(closes), days)
    assert earned == pytest.approx([0, 0, 100, -120, -120])


# O que mexeu


def test_what_moved_the_value_adds_up_and_tells_what_had_no_close():
    monday, tuesday = date(2026, 12, 28), date(2026, 12, 29)
    series = {
        "WEGE3": [(monday, 43.0), (tuesday, 44.0)],
        "KNCR11": [(monday, 100.0), (tuesday, 99.0)],
        "AXIA3": [(monday, 50.0)],
    }
    held = [move(1, date(2026, 10, 15), "100", "38"), move(2, date(2026, 10, 15), "10", "90"),
            move(3, date(2026, 10, 15), "10", "50")]  # fmt: skip
    day = wealth(*held, **series).day
    assert (day.previous_date, day.session_date) == (monday, tuesday)
    assert (day.change, day.change_pct) == (90, 1.55)  # 90 sobre 5.800
    assert [(i.symbol, i.asset_class, i.change, i.change_pct) for i in day.items] == [
        ("WEGE3", "stock", 100, 2.33),
        ("KNCR11", "fii", -10, -1),
    ]
    assert day.without_close == ["AXIA3"]


def test_what_was_sold_or_bought_on_the_day_counts_only_what_it_made():
    monday, tuesday = date(2026, 12, 28), date(2026, 12, 29)
    series = {"WEGE3": [(monday, 43.0), (tuesday, 44.0)], "KNCR11": [(monday, 100.0), (tuesday, 99.0)]}  # fmt: skip
    moves = [BUY, move(1, tuesday, "100", "43.5", kind="sell"), move(2, tuesday, "10", "98")]
    day = wealth(*moves, **series).day
    assert {i.symbol: i.change for i in day.items} == {"WEGE3": 50, "KNCR11": 10}
    trade = [move(3, tuesday, "10", "50"), move(3, tuesday, "10", "52", kind="sell")]
    traded = wealth(BUY, *trade, **series, AXIA3=[(monday, 50.0), (tuesday, 51.0)]).day
    assert {i.symbol: i.change for i in traded.items} == {"WEGE3": 100, "AXIA3": 20}
    # Comprado depois do pregão: ainda não mexeu em nada.
    later = wealth(BUY, move(2, date(2026, 12, 30), "10", "98"), **series).day
    assert [i.symbol for i in later.items] == ["WEGE3"]


def test_cents_left_over_go_to_the_largest():
    for amounts in ({1: 1.004, 2: 0.004, 3: 0.004}, {1: -2.345, 2: 1.115, 3: 0.3349}):
        cents = to_cents(amounts)
        assert round(sum(cents.values()), 2) == round(sum(amounts.values()), 2)
    assert to_cents({1: 1.004, 2: 0.004, 3: 0.004}) == {1: 1.01, 2: 0, 3: 0}
    assert to_cents({}) == {}


# O que vai cair na conta


def test_payouts_and_ends_of_papers_come_together_by_date():
    papers = [
        paper("LCI1", name="LCI Banco Exemplo", maturity=date(2027, 1, 22),
              maturity_value=D("1100"), maturity_tax=D(0)),
        paper("CDB1", maturity=date(2027, 8, 18), maturity_value=D("1200"), maturity_tax=D("35")),
        paper("CDB2", value="1000", maturity=date(2027, 9, 1), basis=ValueBasis.COST),
        paper("LONGE", maturity=date(2028, 1, 22), maturity_value=D("1100")),
        paper("PASSOU", maturity=date(2026, 12, 29), maturity_value=D("1100")),
    ]  # fmt: skip
    rows = [
        payout("jcp", "1", date(2026, 12, 1), date(2027, 1, 29), "announced", "0.825", "estimated"),
        payout("dividend", "2", date(2026, 12, 1), None, "announced"),
        payout("dividend", "9", date(2025, 12, 1), None, "announced"),
        payout("dividend", "3", date(2026, 11, 1), date(2026, 12, 1)),
    ]
    answer = wealth(BUY, books={OffExchangeClass.FIXED_INCOME: Book(papers)}, payouts={1: rows})
    assert [(u.key, str(u.date), u.kind, u.amount, u.basis, u.tax) for u in answer.upcoming] == [
        ("LCI1", "2027-01-22", "maturity", 1100, "estimated", "exempt"),
        ("WEGE3", "2027-01-29", "jcp", 82.5, "announced", "deducted"),
        ("CDB1", "2027-08-18", "maturity", 1165, "estimated", "deducted"),
        ("CDB2", "2027-09-01", "maturity", 1000, "current_value", "unknown"),
        ("WEGE3", "None", "dividend", 200, "announced", "exempt"),
    ]


def test_why_something_counts_by_the_amount_invested():
    papers = [paper("SEM", basis=ValueBasis.COST, needs_rate=True), paper("IPCA", basis=ValueBasis.COST)]  # fmt: skip
    waiting = paper("F", asset_class=OffExchangeClass.FUND, basis=ValueBasis.COST)
    books = {
        OffExchangeClass.FIXED_INCOME: Book(papers),
        OffExchangeClass.FUND: Book([waiting]),
    }
    reasons = {item.key: item.reason for item in wealth(books=books).incomplete}
    assert reasons == {"SEM": "no_rate", "IPCA": "no_index", "F": "no_quota"}


def test_the_range_of_the_whole_leaves_still_what_has_no_projection():
    answer = wealth(BUY, books={OffExchangeClass.FUND: Book([fund("1100")])})
    whole = answer.projections[0].whole
    # 5.500 no total; 4.400 variam de −440 a +880.
    assert (whole.lower, whole.middle, whole.upper) == (5060, 5500, 6380)
    assert (whole.lower_pct, whole.middle_pct, whole.upper_pct) == (-8, 0, 16)
    mostly_out = wealth(BUY, books={OffExchangeClass.FUND: Book([fund("5000")])})
    assert mostly_out.projections[0].whole is None
