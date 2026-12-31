"""How much the whole portfolio falls, and the answer of the risk screen. All invented."""

from datetime import date

import pytest
from test_wealth import move
from test_wealth_performance import (
    FIXED,
    FUND,
    MISSING,
    SESSIONS,
    WEGE,
    Benchmarks,
    cdb,
    fixed,
    fund,
    price,
    put,
    service,
    walk_from,
)

from app.services.portfolio_service import PortfolioError

IBOV = walk_from(120_000, 3)
# Anda duas vezes o Ibovespa, para cima e para baixo.
DOUBLE = [(SESSIONS[0], 50.0)]
for (_, before), (day, after) in zip(IBOV, IBOV[1:]):
    DOUBLE.append((day, DOUBLE[-1][1] * (1 + 2 * (after / before - 1))))


def risk_of(*moves, **options):
    return service(*moves, benchmarks=Benchmarks(ibov=IBOV), **options).risk("p")


def test_fixed_income_stands_still_when_the_exchange_falls():
    entry = SESSIONS[-10]  # comprado há duas semanas: vale o passado dos preços
    buy = move(1, entry, "100", str(round(price(DOUBLE, entry), 2)))
    book = {FIXED: fixed([cdb()], [put(date(2026, 2, 2), 10_000)])}
    answer = risk_of(buy, books=book, WEGE3=DOUBLE)
    shares = 100 * DOUBLE[-1][1]
    drop = answer.market.ibov_drop
    assert drop.change == pytest.approx(-0.20 * shares, abs=0.05)
    assert drop.change_pct == pytest.approx(-20 * shares / answer.total, abs=0.02)
    assert drop.left_out == []


def test_a_fund_enters_with_sixty_quotas():
    rows = [(day, value / 50) for day, value in DOUBLE]
    whole = risk_of(books={FUND: fund(date(2026, 1, 12), "4000", rows)}, WEGE3=WEGE)
    assert whole.market.ibov_drop.change_pct == pytest.approx(-20, abs=0.05)
    new = {FUND: fund(date(2026, 11, 12), "4000", rows[-40:])}
    entry = SESSIONS[-30]
    answer = risk_of(move(1, entry, "10", "40"), books=new, WEGE3=DOUBLE)
    drop = answer.market.ibov_drop
    assert [(row.name, row.asset_class) for row in drop.left_out] == [("FUNDO", "fund")]
    assert drop.change == pytest.approx(-0.20 * 10 * DOUBLE[-1][1], abs=0.05)
    assert risk_of(books=new).market.ibov_drop is None


def test_the_largest_fall_of_the_whole_discounts_deposits():
    """Metade parada e metade em um papel que cai 20%: a carteira cai 10%.

    No meio da queda entra um depósito, que não pode escondê-la.
    """
    start, low, back = SESSIONS[-120], SESSIONS[-80], SESSIONS[-40]
    rows = [(day, 8.0 if low <= day < back else 10.0) for day in SESSIONS]
    still = fixed([cdb("LIG1", None, "lig", None)], [put(start, 1000, "LIG1"), put(SESSIONS[-70], 5000, "LIG1")])  # fmt: skip
    answer = risk_of(move(1, start, "100", "10"), books={FIXED: still}, WEGE3=rows)
    fall = answer.market.max_fall
    assert (fall.change_pct, fall.start_date, fall.end_date) == (-10, SESSIONS[-81], low)
    # A mesma queda sobre o total de hoje.
    assert fall.change == -700 and answer.total == 7000
    # Com o depósito, a alta de 25% na bolsa vira só 200 sobre 6.800.
    assert fall.to_recover_pct == pytest.approx(100 * (1 / (0.9 * 7000 / 6800) - 1), abs=0.01)


def test_the_largest_fall_waits_for_sixty_sessions():
    rows = [(day, 10.0 + i % 3) for i, day in enumerate(SESSIONS)]
    enough = risk_of(move(1, SESSIONS[-60], "100", "10"), WEGE3=rows).market
    assert enough.sessions_missing == 0 and enough.max_fall
    few = risk_of(move(1, SESSIONS[-41], "100", "10"), WEGE3=rows).market
    assert (few.sessions_missing, few.max_fall) == (19, None)


def test_the_answer_of_a_small_portfolio():
    treasury = cdb("TESOURO SELIC 2029", None, "treasury", "selic", issuer=None, maturity_date=date(2029, 3, 1))  # fmt: skip
    papers = [cdb("LCI1", "92", "lci", maturity_date=date(2027, 8, 10)), treasury]
    entries = [put(date(2026, 11, 3), 1800, "LCI1"), put(date(2026, 11, 19), 700, treasury.code)]
    quotas = [(day, 1 + i / 1000) for i, day in enumerate(SESSIONS)]
    books = {FIXED: fixed(papers, entries), FUND: fund(date(2026, 11, 10), "1400", quotas)}
    answer = risk_of(books=books)
    assert round(sum(line.value for line in answer.schedule), 2) == answer.total
    assert [(line.when, line.year) for line in answer.schedule] == [
        ("now", None),
        ("year", 2027),
        ("fund_rules", None),
    ]
    (paper,) = answer.schedule[1].papers
    assert (paper.name, paper.label, paper.date) == ("LCI Banco Exemplo", "LCI", date(2027, 8, 10))
    assert [row.name for row in answer.dependence.items] == ["Banco Exemplo", "Governo federal"]
    assert answer.dependence.top_sector is None and answer.dependence.spread.names == ["FUNDO"]
    guarantee = answer.guarantee
    assert (guarantee.limit, guarantee.ceiling, guarantee.banks_count) == (250_000, 1_000_000, 1)
    assert guarantee.outside is None and not guarantee.has_value_at_cost
    assert guarantee.covered.value + guarantee.government.value == pytest.approx(
        answer.total - answer.schedule[-1].value
    )


def test_missing_table_empty_and_simulated():
    class NoTable:
        def positions(self, _today):
            raise MISSING

    entry = date(2026, 3, 2)
    buy = move(1, entry, "100", price(WEGE, entry))
    answer = risk_of(buy, books={FIXED: NoTable(), FUND: NoTable()})
    assert answer.unavailable_classes == ["fixed_income", "fund"]
    assert answer.guarantee is None and answer.market.ibov_drop
    empty = risk_of()
    assert (empty.total, empty.dependence.items, empty.schedule) == (0, [], [])
    assert (empty.market.ibov_drop, empty.market.sessions_missing) == (None, 0)
    with pytest.raises(PortfolioError):
        risk_of(kind="simulated")


def test_only_the_book_knows_when_the_treasury_buys_back():
    held = fixed(
        [cdb("TESOURO RENDA+ 2045", None, "treasury", "ipca", issuer=None), cdb()],
        [put(date(2026, 11, 3), 100, "TESOURO RENDA+ 2045"), put(date(2026, 11, 3), 100)],
    ).positions(date(2026, 12, 30))
    dates = {position.key: position.sellable_from for position in held}
    assert dates == {"TESOURO RENDA+ 2045": date(2027, 1, 2), "CDB1": None}
