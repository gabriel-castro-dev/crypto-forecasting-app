"""Value, history and tax of fixed income. Every paper here is fictitious."""

from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from app.portfolio.fixed_income import (
    CdiIndex,
    CostReason,
    FixedIncomeBook,
    Indexer,
    MovementKind,
    Paper,
    PaperKind,
    PaperMovement,
    ReportedValue,
)
from app.portfolio.fixed_income_tax import estimate_tax
from app.portfolio.off_exchange import OffExchangeBook, ValueBasis

START = date(2026, 6, 1)  # segunda
# 0,05% ao dia, de segunda a sexta.
CDI = [(day, 0.05) for day in (START + timedelta(days=i) for i in range(214)) if day.weekday() < 5]
TEN_DAYS = date(2026, 6, 15)  # dez dias úteis depois
TWENTY_DAYS = date(2026, 6, 29)


def paper(code="CDB0000TEST", kind=PaperKind.CDB, **terms):
    return Paper(code=code, kind=kind, id=code, **terms)


def move(kind, day, amount, quantity=1000, code="CDB0000TEST", price=None):
    return PaperMovement(
        code=code,
        kind=MovementKind(kind),
        movement_date=day,
        quantity=D(quantity),
        amount=None if amount is None else D(str(amount)),
        unit_price=price and D(str(price)),
    )


def book(terms, *movements, reports=(), cdi=CDI):
    return FixedIncomeBook([terms], movements, reports, cdi)


def only(held):
    (holding,) = held
    return holding


@pytest.mark.parametrize(
    ("indexer", "rate", "value"),
    [
        ("cdi", 100, "1005.01"),  # 1,0005^10
        ("cdi", 80, "1004.01"),  # 1,0004^10
        ("prefixed", D("13.4"), "1005.00"),  # 1,134^(10/252) = 1,005003
        ("cdi_plus", D("2.52"), "1006.00"),  # 1,0005^10 × 1,0252^(10/252) = 1,0060053
        ("selic", None, "1005.01"),
    ],
)
def test_value_by_the_rate(indexer, rate, value):
    terms = paper(indexer=Indexer(indexer), rate=rate and D(rate))
    holding = only(book(terms, move("application", START, 1000)).holdings(TEN_DAYS))
    assert (str(holding.value), holding.basis) == (value, ValueBasis.ESTIMATED)
    assert holding.value_date == TEN_DAYS
    assert holding.gain == holding.value - 1000


@pytest.mark.parametrize(
    ("terms", "reason"),
    [
        ({}, CostReason.RATE_UNKNOWN),
        ({"indexer": Indexer.CDI}, CostReason.RATE_UNKNOWN),
        ({"indexer": Indexer.IPCA, "rate": D(6)}, CostReason.INDEX_NOT_AVAILABLE),
    ],
)
def test_without_a_usable_rate_the_value_is_the_cost_and_says_so(terms, reason):
    holding = only(book(paper(**terms), move("application", START, 1000)).holdings(TEN_DAYS))
    assert (holding.value, holding.basis, holding.cost_reason) == (1000, ValueBasis.COST, reason)
    assert (holding.gain, holding.tax, holding.value_date) == (None, None, START)


def test_without_cdi_the_value_is_the_cost():
    terms = paper(indexer=Indexer.CDI, rate=D(100))
    holding = only(book(terms, move("application", START, 1000), cdi=[]).holdings(TEN_DAYS))
    assert (holding.value, holding.cost_reason) == (1000, CostReason.CDI_MISSING)


def test_redemptions_of_the_same_paper_reveal_the_rate():
    # 80% do CDI: em dez dias, 1,0004^10 = 1,00400721.
    held = book(
        paper(),
        move("application", START, 1000),
        move("redemption", TEN_DAYS, "301.20", 300, price="1.00400721"),
    )
    holding = only(held.holdings(TWENTY_DAYS))
    assert (holding.quantity, holding.invested) == (700, 700)
    assert str(holding.value) == "705.62"  # 700 × 1,0004^20
    assert (holding.basis, holding.observed_cdi_pct) == (ValueBasis.ESTIMATED, 80.0)


@pytest.mark.parametrize(
    ("kind", "extra"),
    [
        # Duas aplicações: não dá para saber de qual saiu o resgate.
        ("cdb", [move("application", TEN_DAYS, 1000)]),
        # Resgate com multa ou deságio: muito abaixo do CDI.
        ("cdb", [move("redemption", TWENTY_DAYS, 100, 100, price="1.001")]),
        # Taxa que muda com o tempo: os resgates discordam.
        ("cdb", [move("redemption", TWENTY_DAYS, 100, 100, price="1.01206")]),
        # LIG vendida no mercado: o preço não é a curva do papel.
        ("lig", []),
    ],
)
def test_doubtful_redemptions_reveal_nothing(kind, extra):
    held = book(
        paper(kind=PaperKind(kind)),
        move("application", START, 1000),
        move("redemption", TEN_DAYS, "301.20", 300, price="1.00400721"),
        *extra,
    )
    holding = only(held.holdings(TWENTY_DAYS))
    assert (holding.basis, holding.observed_cdi_pct) == (ValueBasis.COST, None)


def test_value_informed_by_b3_comes_first_and_then_is_the_starting_point():
    terms = paper(indexer=Indexer.CDI, rate=D(100))
    report = ReportedValue("CDB0000TEST", TEN_DAYS, D(1000), D("1010"))
    held = book(
        terms,
        move("application", START, 1000),
        move("redemption", TWENTY_DAYS, "510", 500),
        reports=[report],
    )
    holding = only(held.holdings(date(2026, 7, 1)))
    assert (holding.value, holding.basis) == (505, ValueBasis.REPORTED)
    assert holding.value_date == TEN_DAYS
    later = only(held.holdings(date(2026, 7, 27)))  # trinta dias úteis depois
    assert (str(later.value), later.basis) == ("512.63", ValueBasis.ESTIMATED)


def test_growth_stops_at_maturity():
    terms = paper(indexer=Indexer.CDI, rate=D(100), maturity_date=TEN_DAYS)
    holding = only(book(terms, move("application", START, 1000)).holdings(TWENTY_DAYS))
    assert (str(holding.value), holding.is_matured) == ("1005.01", True)


def test_the_oldest_application_is_redeemed_first():
    held = book(
        paper(),
        move("application", START, 1000),
        move("application", TEN_DAYS, 1100, 1000),
        move("redemption", TWENTY_DAYS, 1700, 1500),
    )
    assert only(held.holdings(TWENTY_DAYS)).invested == 550


def test_a_redeemed_paper_disappears_and_a_gap_in_the_history_is_told():
    whole = book(paper(), move("application", START, 1000), move("redemption", TEN_DAYS, 1005))
    assert whole.holdings(TEN_DAYS) == [] and whole.missing_history() == []
    gap = book(paper(), move("application", START, 400, 400), move("redemption", TEN_DAYS, 1005))
    assert gap.holdings(TEN_DAYS) == []
    assert [m.quantity for m in gap.missing_history()] == [600]


def test_position_opens_what_has_no_history_and_never_adds_to_it():
    opening = move("opening", TEN_DAYS, None, price="1.02")
    alone = only(book(paper(), opening).holdings(TEN_DAYS))
    assert (alone.value, alone.invested, alone.gain) == (1020, None, None)
    # O extrato completo chegou depois: a história explica a mesma quantidade.
    explained = only(book(paper(), move("application", START, 1000), opening).holdings(TEN_DAYS))
    assert (explained.quantity, explained.invested) == (1000, 1000)
    partial = only(book(paper(), move("application", START, 300, 300), opening).holdings(TEN_DAYS))
    assert partial.quantity == 1000


def test_quantity_that_differs_from_b3_is_shown():
    movements = [
        move("application", START, 1000),
        move("application", START, 50, 50, "LCI0000TEST"),
    ]
    held = FixedIncomeBook(
        [paper(), paper("LCI0000TEST", PaperKind.LCI)],
        movements,
        [ReportedValue("CDB0000TEST", TEN_DAYS, D(900), D(905))],
        CDI,
    )
    assert {h.paper.code: h.reported_quantity for h in held.holdings(TEN_DAYS)} == {
        "CDB0000TEST": 900,
        "LCI0000TEST": 0,
    }


def test_history_separates_yield_from_money_moved():
    held: OffExchangeBook = book(
        paper(indexer=Indexer.CDI, rate=D(100)),
        move("application", START, 1000),
        move("redemption", date(2026, 6, 17), "502.51", 500),
    )
    days = [START, TEN_DAYS, TWENTY_DAYS]
    assert [(str(d.value), str(d.net_flow)) for d in held.history(days)] == [
        ("1000.00", "1000.00"),
        ("1005.01", "0.00"),
        ("505.02", "-502.51"),  # resgate entre os dois dias
    ]
    # Antes do primeiro dia pedido, o dinheiro já está no valor.
    assert [str(d.net_flow) for d in held.history([TEN_DAYS])] == ["0.00"]
    assert held.history([]) == []


def test_positions_follow_the_common_interface():
    terms = paper(issuer="Banco Fictício", indexer=Indexer.CDI, rate=D(100))
    position = only(book(terms, move("application", START, 1000)).positions(TEN_DAYS))
    assert (position.key, position.name) == ("CDB0000TEST", "CDB Banco Fictício")
    assert (position.invested, str(position.value)) == (1000, "1005.01")


@pytest.mark.parametrize(
    ("indexer", "rate", "expected"),
    [
        # CDI de 0,05% ao dia: 1,0005^252 − 1 = 13,4246% ao ano.
        ("cdi", D(110), 0.147671),
        ("cdi_plus", D(2), 0.156931),
        ("selic", None, 0.134246),
        ("prefixed", D(12), 0.12),
        ("ipca", D(6), None),
        ("cdi", None, None),
        (None, None, None),
    ],
)
def test_positions_tell_the_maturity_and_the_yearly_rate(indexer, rate, expected):
    due = date(2028, 6, 1)
    terms = paper(indexer=indexer and Indexer(indexer), rate=rate, maturity_date=due)
    position = only(book(terms, move("application", START, 1000)).positions(TEN_DAYS))
    assert position.maturity == due
    assert position.annual_rate == (expected and pytest.approx(D(str(expected)), abs=D("2e-6")))


@pytest.mark.parametrize(("indexer", "expected"), [(None, "0.1074"), ("prefixed", "0.1060")])
def test_yearly_rate_seen_in_redemptions(indexer, expected):
    # 80% do CDI: 13,4246% × 0,8. No prefixado, 1,0004^252 − 1.
    held = book(
        paper(indexer=indexer and Indexer(indexer)),
        move("application", START, 1000),
        move("redemption", TEN_DAYS, "301.20", 300, price="1.00400721"),
    )
    rate = only(held.positions(TWENTY_DAYS)).annual_rate
    assert rate.quantize(D("0.0001")) == D(expected)


def test_cdi_known_until_the_next_business_day():
    index = CdiIndex(CDI[:5])  # a taxa da sexta, 5/6, rende até a segunda, 8/6
    assert index.known_until(date(2026, 6, 7)) == date(2026, 6, 7)
    assert index.known_until(date(2026, 6, 20)) == date(2026, 6, 8)


@pytest.mark.parametrize(
    ("kind", "applied", "redeemed", "issued", "iof", "income_tax"),
    [
        # Tabela regressiva: 180, 181, 361 e 721 dias.
        ("cdb", date(2026, 1, 1), date(2026, 6, 30), None, "0", "22.5"),
        ("cdb", date(2026, 1, 1), date(2026, 7, 1), None, "0", "20"),
        ("treasury", date(2026, 1, 1), date(2026, 12, 28), None, "0", "17.5"),
        ("rdb", date(2024, 1, 1), date(2025, 12, 22), None, "0", "15"),
        # IOF: 96% no 1º dia, 66% no 10º e 3% no 29º; o IR vem depois.
        ("cdb", date(2026, 6, 1), date(2026, 6, 2), None, "96", "0.9"),
        ("cdb", date(2026, 6, 1), date(2026, 6, 11), None, "66", "7.65"),
        ("cdb", date(2026, 6, 1), date(2026, 6, 30), None, "3", "21.825"),
        # Lei 15.588/2026.
        ("lci", date(2026, 12, 31), date(2027, 12, 31), None, "0", "0"),
        ("lci", date(2027, 1, 4), date(2027, 12, 31), None, "0", "5"),
        ("lig", date(2027, 1, 4), date(2027, 12, 31), date(2027, 1, 4), "0", "5"),
        ("lcd", date(2027, 1, 4), date(2027, 12, 31), None, "0", "0"),
    ],
)
def test_tax_on_a_gain_of_100(kind, applied, redeemed, issued, iof, income_tax):
    tax = estimate_tax(kind, applied, redeemed, D(100), issued)
    assert (tax.iof, tax.income_tax) == (D(iof), D(income_tax))


@pytest.mark.parametrize(
    ("kind", "applied", "issued"),
    [
        ("debenture", date(2026, 1, 1), None),  # incentivada ou comum
        ("cdb", None, None),  # veio da Posição, sem a data da aplicação
        ("lig", date(2027, 1, 4), None),  # comprada de outra pessoa ou nova
        ("lig", date(2027, 1, 4), date(2026, 12, 1)),
    ],
)
def test_tax_is_unknown_when_the_rule_depends_on_what_is_not_known(kind, applied, issued):
    assert estimate_tax(kind, applied, date(2027, 12, 31), D(100), issued) is None


def test_a_loss_pays_no_tax():
    tax = estimate_tax("cdb", date(2026, 1, 1), date(2026, 12, 1), D(-5))
    assert (tax.iof, tax.income_tax) == (0, 0)


@pytest.mark.parametrize(("kind", "tax"), [("cdb", "26.57"), ("lci", "0.00"), ("debenture", None)])
def test_value_and_tax_expected_at_the_end_of_the_paper(kind, tax):
    # Prefixado a 26% ao ano: 10 pregões até hoje e 126 até o fim, 1,26^(136/252) = 1,132839.
    # 196 dias corridos: 20% de imposto sobre 132,84.
    terms = paper(
        kind=PaperKind(kind), indexer=Indexer.PREFIXED, rate=D(26), maturity_date=date(2026, 12, 14)
    )
    (held,) = book(terms, move("application", START, 1000)).positions(TEN_DAYS)
    assert str(held.maturity_value) == "1132.84"
    assert (held.maturity_tax and str(held.maturity_tax)) == (tax if tax != "0.00" else D(0))
    assert not held.needs_rate


@pytest.mark.parametrize(("indexer", "asks"), [(None, True), (Indexer.IPCA, False)])
def test_only_a_rate_the_person_can_tell_is_asked(indexer, asks):
    terms = paper(indexer=indexer, rate=indexer and D(6), maturity_date=date(2027, 6, 1))
    (held,) = book(terms, move("application", START, 1000)).positions(TEN_DAYS)
    assert (held.basis, held.maturity_value, held.needs_rate) == (ValueBasis.COST, None, asks)


def test_flows_are_every_movement():
    held = book(
        paper(), move("application", START, 1000), move("redemption", TEN_DAYS, "301.20", 300)
    )
    assert held.flows() == [(START, 1000), (TEN_DAYS, D("-301.20"))]
