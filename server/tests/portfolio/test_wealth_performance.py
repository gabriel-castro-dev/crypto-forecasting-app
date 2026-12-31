"""What everything earned next to the CDI and the Ibovespa. Every number here is invented."""

import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D

import pytest
from postgrest.exceptions import APIError
from test_income import payout
from test_portfolio_service import FakeAssets, FakePayouts, FakePortfolios
from test_wealth import Bars, Forecasts, move

from app.market_data.calendar import closed_sessions
from app.portfolio.fixed_income import (
    FixedIncomeBook,
    Indexer,
    MovementKind,
    Paper,
    PaperKind,
    PaperMovement,
    ReportedValue,
)
from app.portfolio.funds import FundMovement, FundMovementKind, FundsBook, QuotaSeries
from app.portfolio.off_exchange import OffExchangeClass
from app.services.asset_forecasts import AssetForecasts
from app.services.portfolio_service import PortfolioError, PortfolioService
from app.services.wealth_service import WealthService

NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
TODAY = date(2026, 12, 30)
SESSIONS = [day for day in closed_sessions(NOW) if day >= date(2024, 1, 2)]
CDI = [(day, 0.05) for day in SESSIONS]
MISSING = APIError({"code": "PGRST205", "message": "x"})
FIXED, FUND = OffExchangeClass


def walk_from(start, seed, swing=0.012):
    """Invented closes, one for each session."""
    draw, price, rows = random.Random(seed), start, []
    for day in SESSIONS:
        price *= 1 + draw.uniform(-swing, swing)
        rows.append((day, round(price, 2)))
    return rows


WEGE, KNCR = walk_from(40.0, 1), walk_from(100.0, 2, 0.004)


class Benchmarks:
    def __init__(self, cdi=CDI, ibov=None):
        self.series = {"CDI": cdi, "IBOV": walk_from(120_000, 3) if ibov is None else ibov}

    def history(self, code, start):
        return [{"date": str(d), "value": v} for d, v in self.series[code] if d >= start]


def cdb(code="CDB1", rate="100", kind="cdb", indexer="cdi", **terms):
    return Paper(
        code=code,
        kind=PaperKind(kind),
        indexer=indexer and Indexer(indexer),
        rate=rate and D(rate),
        issuer=terms.pop("issuer", "Banco Exemplo"),
        **terms,
    )


def put(day, amount, code="CDB1", kind="application", quantity=None):
    return PaperMovement(
        code=code,
        kind=MovementKind(kind),
        movement_date=day,
        quantity=D(quantity or amount),
        amount=D(str(amount)),
    )


def fixed(papers, movements, reports=()):
    return FixedIncomeBook(papers, movements, reports, CDI)


def fund(day, amount, rows):
    quotas = QuotaSeries([d for d, _ in rows], [D(str(q)) for _, q in rows])
    applied = FundMovement(
        fund_name="FUNDO", cnpj="1", kind=FundMovementKind.APPLICATION, day=day, gross=D(amount)
    )
    return FundsBook([applied], [], {"1": [quotas]}, {})


def service(*moves, books=None, benchmarks=None, payouts=None, kind="real", **series):
    portfolios = FakePortfolios(*moves)
    portfolios.portfolios = [{"id": "p", "kind": kind, "name": "Longo prazo"}]
    benchmarks, ranges = benchmarks or Benchmarks(), AssetForecasts(Forecasts(MISSING))
    exchange = PortfolioService(
        portfolios, FakeAssets(), Bars(**series or {"WEGE3": WEGE, "KNCR11": KNCR}), benchmarks,
        ranges, payouts and FakePayouts(payouts), now=NOW,
    )  # fmt: skip
    readers = {FIXED: fixed([], []), FUND: FundsBook([], [], {}, {})} | (books or {})
    readers = {name: (lambda _id, book=book: book) for name, book in readers.items()}
    return WealthService(exchange, ranges, benchmarks, readers, now=NOW)


def performance(*moves, period="all", **options):
    return service(*moves, **options).performance("p", period)


def closes(account):
    left = account.previous_value + account.contributions + account.earned - account.income
    return round(left, 2) == account.value


def price(rows, day):
    return dict(rows)[day]


# A conta


def test_what_a_deposit_adds_is_not_what_it_earned():
    first, middle = date(2026, 3, 2), date(2026, 8, 3)
    alone = performance(move(1, first, "100", price(WEGE, first)))
    also = performance(
        move(1, first, "100", price(WEGE, first)), move(2, middle, "500", price(KNCR, middle))
    )
    (stock,) = [row for row in also.classes if row.asset_class == "stock"]
    assert stock.earned == alone.account.earned
    gain = 500 * (KNCR[-1][1] - price(KNCR, middle))
    assert also.account.earned == pytest.approx(alone.account.earned + gain, abs=0.01)
    assert closes(also.account)


def test_taking_everything_out_and_coming_back_does_not_break_the_account():
    a, b, c = date(2026, 2, 2), date(2026, 5, 4), date(2026, 9, 1)
    rows = [
        move(1, a, "100", price(WEGE, a)),
        move(1, b, "100", price(WEGE, b), kind="sell"),
        move(1, c, "200", price(WEGE, c)),
    ]
    answer = performance(*rows)
    expected = 100 * (price(WEGE, b) - price(WEGE, a)) + 200 * (WEGE[-1][1] - price(WEGE, c))
    assert answer.account.earned == pytest.approx(expected, abs=0.02)
    assert answer.comparison.points[-1].portfolio == answer.account.earned


def test_a_paper_at_the_cdi_never_wins_nor_loses_to_it():
    draw = random.Random(7)
    for _ in range(30):
        days = sorted(draw.sample(SESSIONS[-400:-25], draw.randint(1, 8)))
        moves = [put(days[0], 10_000)]
        moves += [
            put(day, draw.randint(100, 9000), kind=draw.choice(["application", "redemption"]))
            for day in days[1:]
        ]
        # Resgate pela curva do papel: uma unidade vale o que rendeu desde a aplicação.
        entries, lots = [], []
        for row in moves:
            if row.kind is MovementKind.APPLICATION:
                lots.append([row.movement_date, float(row.quantity)])
                entries.append(row)
                continue
            left = float(row.quantity) if sum(q for _, q in lots) >= row.quantity else 0
            if not left:
                continue
            amount = 0.0
            for lot in lots:
                taken = min(lot[1], left)
                grown = sum(lot[0] <= day < row.movement_date for day, _ in CDI)
                amount += taken * 1.0005**grown
                lot[1] -= taken
                left -= taken
            entries.append(
                put(row.movement_date, round(amount, 6), kind="redemption", quantity=row.quantity)
            )
        answer = performance(books={FIXED: fixed([cdb()], entries)})
        comparison = answer.comparison
        assert comparison.portfolio.earned == pytest.approx(comparison.cdi.earned, abs=0.03)
        assert closes(answer.account)


def big_portfolio():
    """Every class, with payouts, sales and money already there before the year."""
    books = {
        FIXED: fixed(
            [cdb(), cdb("LCI1", "90", "lci"), cdb("LIG1", None, "lig", None)],
            [
                put(date(2025, 3, 3), 10_000),
                put(date(2026, 4, 1), 5000, "LCI1"),
                put(date(2026, 2, 10), 3000, "LIG1"),
                put(date(2026, 7, 1), "2137.77", kind="redemption", quantity=2000),
            ],
        ),
        FUND: fund(date(2026, 1, 12), "4000", [(d, 1 + i / 5000) for i, (d, _) in enumerate(WEGE)]),
    }
    rows = [
        move(1, date(2025, 5, 5), "333", "38.17"),
        move(1, date(2026, 6, 1), "77", "41.03", kind="sell"),
        move(2, date(2026, 6, 1), "31", "99.99"),
    ]
    paid = [payout("dividend", "0.3333", date(2026, m, 3), date(2026, m, 20)) for m in (2, 8, 11)]
    return service(*rows, books=books, payouts={1: paid})


@pytest.mark.parametrize("period", ["6m", "ytd", "12m", "all"])
def test_every_period_closes_to_the_cent(period):
    answer = big_portfolio().performance("p", period)
    assert (answer.period, answer.periods) == (period, ["6m", "ytd", "12m", "all"])
    assert closes(answer.account)
    assert round(sum(row.earned for row in answer.classes), 2) == answer.account.earned
    assert [row.earned for row in answer.classes] == sorted(
        (row.earned for row in answer.classes), reverse=True
    )
    comparison, last = answer.comparison, answer.comparison.points[-1]
    assert (last.portfolio, last.cdi, last.ibov) == (
        answer.account.earned,
        comparison.cdi.earned,
        comparison.ibov.earned,
    )
    first = comparison.points[0]
    assert (first.portfolio, first.cdi, first.ibov) == (0, 0, 0)
    assert len(comparison.points) <= 260 and last.date == TODAY
    lines = [comparison.portfolio, comparison.cdi, comparison.ibov]
    by_money = sorted(range(3), key=lambda i: lines[i].earned)
    assert by_money == sorted(range(3), key=lambda i: lines[i].earned_pct)


def test_the_start_screen_and_the_performance_screen_say_the_same():
    wealth = big_portfolio()
    year, tab = wealth.wealth("p", 12).year, wealth.performance("p", "ytd")
    assert (year.previous_value, year.contributions, year.earned, year.income, year.value) == (
        tab.account.previous_value,
        tab.account.contributions,
        tab.account.earned,
        tab.account.income,
        tab.account.value,
    )
    assert year.start_date == tab.start_date == date(2025, 12, 31)
    assert year.cdi.earned == tab.comparison.cdi.earned


def test_the_same_when_the_portfolio_began_in_the_year():
    wealth = service(books={FIXED: fixed([cdb(rate="80")], [put(date(2026, 9, 1), 5000)])})
    year, tab = wealth.wealth("p", 12).year, wealth.performance("p", "ytd")
    assert (year.earned, year.cdi.earned) == (tab.account.earned, tab.comparison.cdi.earned)
    assert year.start_date == tab.start_date == date(2026, 9, 1)


def test_one_deposit_of_the_whole_period_is_the_average_money():
    entry = date(2026, 6, 1)
    answer = performance(books={FIXED: fixed([cdb()], [put(entry, 1000)])})
    assert answer.comparison.average_capital == 1000
    assert answer.comparison.portfolio.earned_pct == pytest.approx(
        answer.account.earned / 10, abs=0.01
    )


def test_two_deposits_in_the_ibovespa_by_hand():
    """1.000 com o índice a 100 e 1.200 com ele a 120; termina a 90.

    A primeira parte vira 900 e a segunda, 900: perdeu 400.
    """
    a, b = date(2026, 6, 1), date(2026, 9, 1)
    ibov = [
        (day, 100.0 if day < date(2026, 7, 1) else 120.0 if day <= b else 90.0) for day in SESSIONS
    ]
    rows = [(day, 10.0) for day in SESSIONS]
    answer = performance(
        move(1, a, "100", "10"),
        move(1, b, "120", "10"),
        benchmarks=Benchmarks(ibov=ibov),
        WEGE3=rows,
    )
    assert (answer.account.earned, answer.comparison.ibov.earned) == (0, -400)


def test_a_payout_leaves_the_comparison_on_the_day_it_was_paid():
    entry, paid = date(2026, 3, 2), date(2026, 6, 10)
    rows = [(day, 10.0) for day in SESSIONS]
    row = payout("dividend", "1", date(2026, 6, 1), paid)
    answer = performance(move(1, entry, "1000", "10"), payouts={1: [row]}, WEGE3=rows)
    assert (answer.account.earned, answer.account.income) == (1000, 1000)
    before, after = (
        sum(start <= day < end for day in SESSIONS) for start, end in ((entry, paid), (paid, TODAY))
    )
    grown = 10_000 * 1.0005**before
    assert answer.comparison.cdi.earned == pytest.approx(
        grown - 10_000 + (grown - 1000) * (1.0005**after - 1), abs=0.01
    )


# Valor parado


def test_a_paper_without_a_rate_is_like_not_having_it():
    known = [put(date(2026, 2, 2), 10_000)]
    other = [put(date(2026, 4, 1), 4000, "LIG1"), put(date(2026, 8, 3), 1000, "LIG1", "redemption")]
    papers = [cdb(), cdb("LIG1", None, "lig", None)]
    alone = performance(books={FIXED: fixed(papers[:1], known)})
    both = performance(books={FIXED: fixed(papers, known + other)})
    assert both.comparison.model_dump(exclude={"covered_pct"}) == alone.comparison.model_dump(
        exclude={"covered_pct"}
    )
    (idle,) = both.idle
    assert (idle.key, idle.value, idle.reason, idle.since) == (
        "LIG1",
        3000,
        "no_rate",
        date(2026, 4, 1),
    )
    assert both.comparison.covered_pct == round(100 - 300_000 / both.account.value, 1)
    told = [cdb(), cdb("LIG1", "100", "lig")]
    back = performance(books={FIXED: fixed(told, known + other[:1])})
    assert back.idle == [] and back.comparison.covered_pct == 100
    assert back.comparison.portfolio.earned > alone.comparison.portfolio.earned


def test_the_start_screen_does_not_count_stopped_money_as_lost_to_the_cdi():
    papers = [cdb(), cdb("LIG1", None, "lig", None)]
    moves = [put(date(2026, 2, 2), 10_000), put(date(2026, 2, 2), 9000, "LIG1")]
    year = service(books={FIXED: fixed(papers, moves)}).wealth("p", 12).year
    assert year.cdi.difference == pytest.approx(0, abs=0.01)


def test_a_paper_that_stopped_before_the_period_is_out_of_its_start():
    papers = [cdb(), cdb("NTNB", "6", "treasury", "ipca")]
    moves = [put(date(2025, 2, 3), 10_000), put(date(2025, 2, 3), 1000, "NTNB")]
    report = ReportedValue("NTNB", date(2025, 6, 2), D(1000), D(1040))
    book = fixed(papers, moves, [report])
    answer = performance(books={FIXED: book}, period="ytd")
    assert answer.account.previous_value > 11_040
    assert answer.comparison.portfolio.earned == pytest.approx(
        answer.comparison.cdi.earned, abs=0.02
    )
    (idle,) = answer.idle
    assert (idle.reason, idle.since, idle.value) == ("old_value", date(2025, 6, 2), 1040)


def test_more_than_half_stopped_there_is_no_comparison():
    papers = [cdb(), cdb("LIG1", None, "lig", None)]
    moves = [put(date(2026, 2, 2), 1000), put(date(2026, 2, 2), 1200, "LIG1")]
    wealth = service(books={FIXED: fixed(papers, moves)})
    answer = wealth.performance("p", "all")
    assert (answer.comparison, answer.no_comparison_reason) == (None, "idle_money")
    assert answer.account.earned > 0 and wealth.wealth("p", 12).year.cdi is None
    (row,) = answer.classes
    # A porcentagem é só sobre o dinheiro que rendeu.
    assert row.earned_pct == pytest.approx(row.earned / 10, abs=0.01)


def test_a_class_all_stopped_has_no_percentage():
    moves = [put(date(2026, 2, 2), 1000, "LIG1")]
    entry = date(2026, 3, 2)
    answer = performance(
        move(1, entry, "100", price(WEGE, entry)),
        books={FIXED: fixed([cdb("LIG1", None, "lig", None)], moves)},
    )
    (row,) = [row for row in answer.classes if row.asset_class == "fixed_income"]
    assert (row.earned, row.earned_pct) == (0, None)


def test_a_fund_with_old_quota_is_told():
    quotas = [(day, 1 + i / 1000) for i, day in enumerate(SESSIONS) if day < date(2026, 11, 1)]
    known = {FIXED: fixed([cdb()], [put(date(2026, 2, 2), 10_000)])}
    answer = performance(books=known | {FUND: fund(date(2026, 5, 4), "2000", quotas)})
    (idle,) = answer.idle
    assert (idle.asset_class, idle.reason, idle.since) == ("fund", "old_value", quotas[-1][0])


# Períodos e casos sem comparação


def test_two_months_of_history_have_one_period():
    moves = [put(date(2026, 11, 3), 1800, "LCI1")]
    book = fixed([cdb("LCI1", "92", "lci")], moves)
    answer = performance(books={FIXED: book}, period="ytd")
    assert (answer.period, answer.periods, answer.start_date) == ("all", ["all"], date(2026, 11, 3))
    assert answer.account.previous_value == 0 and answer.account.contributions == 1800
    assert answer.comparison.ibov is None and answer.tax_free_kinds == ["lci"]


def test_less_than_twenty_sessions_is_too_early():
    enough, few = SESSIONS[-20], SESSIONS[-19]
    for day, reason in ((enough, None), (few, "short_history")):
        answer = performance(books={FIXED: fixed([cdb()], [put(day, 1000)])})
        assert answer.no_comparison_reason == reason
        assert (answer.comparison is None) == (reason is not None)
        assert answer.account.value > 1000


def test_without_the_cdi_or_the_price_of_the_main_asset_there_is_no_comparison():
    book = {FIXED: fixed([cdb()], [put(date(2026, 2, 2), 1000)])}
    for benchmarks in (Benchmarks(cdi=[]), Benchmarks(cdi=CDI[:-30])):
        assert performance(books=book, benchmarks=benchmarks).no_comparison_reason == "no_cdi"
    big, small = (move(3, date(2026, 11, 10), units, "50") for units in ("100", "1"))
    assert performance(big, books=book).no_comparison_reason == "no_prices"
    answer = performance(small, books=book)
    assert answer.comparison and answer.left_out == ["AXIA3"]


def test_a_missing_table_leaves_the_rest_standing():
    class NoTable:
        def positions(self, _today):
            raise MISSING

    entry = date(2026, 3, 2)
    answer = performance(move(1, entry, "100", price(WEGE, entry)), books={FUND: NoTable()})
    assert answer.unavailable_classes == ["fund"] and answer.comparison


def test_empty_emptied_and_simulated():
    empty = performance()
    assert (empty.account, empty.comparison, empty.classes, empty.periods) == (
        None,
        None,
        [],
        ["all"],
    )
    a, b = date(2024, 5, 2), date(2024, 8, 1)
    gone = [
        move(1, a, "10", price(WEGE, a)),
        move(1, b, "10", price(WEGE, b), kind="sell"),
    ]
    answer = performance(*gone, period="ytd")
    assert (answer.account.value, answer.comparison, answer.no_comparison_reason) == (0, None, None)
    whole = performance(*gone)
    assert whole.comparison.portfolio.earned == whole.account.earned
    with pytest.raises(PortfolioError, match="carteira real"):
        performance(kind="simulated")


def test_position_without_a_purchase_enters_by_the_price_of_the_day():
    day = date(2026, 3, 2)
    answer = performance(move(1, day, "100", kind="initial_position"))
    assert answer.has_informed_positions
    assert answer.account.contributions == pytest.approx(100 * price(WEGE, day))
    assert answer.account.earned == pytest.approx(100 * (WEGE[-1][1] - price(WEGE, day)))


def test_a_long_history_has_few_points():
    a = SESSIONS[0] + timedelta(days=1)
    answer = performance(books={FIXED: fixed([cdb()], [put(a, 1000)])})
    days = [point.date for point in answer.comparison.points]
    assert len(days) == 260 and days == sorted(set(days))
