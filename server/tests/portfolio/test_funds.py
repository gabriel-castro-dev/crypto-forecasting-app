"""Position, estimated tax and daily value of funds. Expected values worked out by hand."""

from datetime import date
from decimal import Decimal as D

import pytest

from app.portfolio.funds import (
    FundBalance,
    FundMovement,
    FundMovementKind,
    FundProfile,
    FundsBook,
    FundTaxRule,
    QuotaSeries,
    iof_rate,
    tax_rate,
)

NAME, CNPJ = "FUNDO FICTICIO", "11222333000181"
APPLY, REDEEM, TAX = FundMovementKind
TODAY = date(2026, 4, 1)


def on(text: str) -> date:
    day, month = text.split("/")
    return date(2026, int(month), int(day))


def move(day, units, quota, kind=APPLY, **extra):
    gross = extra.pop("gross", None) or (D(units) * D(quota)).quantize(D("0.01"))
    return FundMovement(
        fund_name=NAME,
        cnpj=CNPJ,
        kind=kind,
        day=on(day),
        units=units and D(units),
        quota=quota and D(quota),
        gross=D(gross),
        **extra,
    )


def balance(day, units, quota, tax="0", start="01/03"):
    gross = D(units) * D(quota)
    return FundBalance(
        fund_name=NAME,
        cnpj=CNPJ,
        day=on(day),
        units=D(units),
        quota=D(quota),
        gross=gross,
        iof=D(0),
        income_tax=D(tax),
        net=gross - D(tax),
        period_start=on(start),
    )


def series(**quotas):
    points = sorted((on(day.strip("d").replace("_", "/")), D(q)) for day, q in quotas.items())
    return QuotaSeries([day for day, _ in points], [q for _, q in points])


def book(movements=(), balances=(), quotes=(), rule=FundTaxRule.STOCKS):
    return FundsBook(
        movements, balances, {CNPJ: list(quotes)}, {CNPJ: FundProfile(CNPJ, "Fictício FIA", rule)}
    )


MOVES = [move("02/03", "100", "2"), move("10/03", "40", "2.5")]
BALANCE = balance("31/03", "140", "3", tax="18")
# O pedido de 02/03 usou a cota do dia seguinte; o saldo de 31/03, a da véspera.
QUOTES = series(
    d02_03="1.9", d03_03="2", d09_03="2.4", d10_03="2.5", d11_03="2.6", d30_03="3", d01_04="3.1"
)


def test_without_published_quota_the_statement_is_the_value():
    (found,) = book(MOVES, [BALANCE]).details(TODAY)
    assert (found.units, found.invested, found.gross, found.net) == (140, 300, 420, 402)
    assert (found.value_date, found.basis) == (on("31/03"), "reported")
    assert (found.quota_source, found.tax_source) == ("statement", "statement")
    (position,) = book(MOVES, [BALANCE]).positions(TODAY)
    assert (position.key, position.name, position.invested) == (CNPJ, "Fictício FIA", 300)


def test_newer_published_quota_updates_value_and_estimates_tax():
    (found,) = book(MOVES, [BALANCE], [QUOTES]).details(TODAY)
    assert (found.gross, found.value_date, found.quota_source) == (434, on("01/04"), "cvm")
    # 15% de 110,00 e de 24,00, uma aplicação de cada vez.
    assert (found.income_tax, found.iof, found.net) == (D("20.10"), 0, D("413.90"))
    assert (found.basis, found.tax_source) == ("reported", "estimated")
    # Até a cota nova sair, vale o extrato.
    assert book(MOVES, [BALANCE], [QUOTES]).details(on("31/03"))[0].income_tax == 18


def test_loss_of_one_application_does_not_reduce_the_tax_of_another():
    moves = [move("02/03", "100", "2"), move("10/03", "100", "4")]
    quotes = series(d02_03="2", d10_03="4", d01_04="3")
    (found,) = book(moves, [], [quotes]).details(TODAY)
    assert (found.gross, found.invested, found.income_tax) == (600, 600, 15)


def test_history_counts_the_money_once_from_the_day_of_the_request():
    days = [on(day) for day in ("27/02", "02/03", "03/03", "09/03", "11/03", "01/04")]
    found = book(MOVES, [BALANCE], [QUOTES]).history(days)
    assert [day.value for day in found] == [0, 200, 200, 240, 364, 434]
    assert [day.net_flow for day in found] == [0, 200, 0, 0, 100, 0]
    # Começar no meio não inventa aporte.
    assert book(MOVES, [BALANCE], [QUOTES]).history(days[3:])[0].net_flow == 0


def test_redemption_takes_the_oldest_units_first():
    moves = [*MOVES, move("20/03", "110", "2.8", REDEEM)]
    quotes = series(d02_03="2", d10_03="2.5", d20_03="2.8", d01_04="3")
    (found,) = book(moves, [], [quotes]).details(TODAY)
    assert (found.units, found.invested, found.gross) == (30, 75, 90)
    history = book(moves, [], [quotes]).history([on("19/03"), on("20/03")])
    assert [(day.value, day.net_flow) for day in history] == [(350, 0), (84, -308)]


def test_fund_fully_redeemed_disappears():
    moves = [move("02/03", "100", "2"), move("20/03", "100", "3", REDEEM)]
    assert book(moves, [balance("31/03", "0", "3")]).details(TODAY) == []


def test_half_yearly_tax_reduces_units_but_not_what_was_invested():
    # 1.000 a 1,00; em 29/05 a cota vale 1,10: 15% de 100,00 = 15,00 em cotas.
    moves = [move("02/01", "1000", "1"), move("29/05", "13.63636364", "1.1", TAX)]
    quotes = series(d02_01="1", d29_05="1.1", d15_06="1.2")
    funds = book(moves, [], [quotes], FundTaxRule.LONG_TERM)
    (found,) = funds.details(on("15/06"))
    assert (found.invested, found.gross) == (1000, D("1183.64"))
    # 22,5% de todo o ganho (198,63) menos os 15,00 já pagos.
    assert found.income_tax == D("29.69")
    assert [day.net_flow for day in funds.history([on("01/05"), on("29/05")])] == [0, 0]


def test_statement_that_starts_after_the_first_purchase():
    (found,) = book(MOVES, [balance("31/03", "200", "3")], [QUOTES]).details(TODAY)
    assert (found.units, found.gross, found.invested) == (200, 620, None)
    assert (found.has_missing_history, found.income_tax, found.net) == (True, None, None)
    funds = book(MOVES, [balance("31/03", "200", "3")], [QUOTES])
    assert funds.positions(TODAY)[0].invested == 620  # sem inventar ganho
    first = funds.history([on("01/03"), on("02/03")])
    assert [(day.value, day.net_flow) for day in first] == [(114, 114), (314, 200)]


def test_bank_informs_fewer_units_than_the_lines_add_up_to():
    (found,) = book(MOVES, [balance("31/03", "40", "3")], [QUOTES]).details(TODAY)
    assert (found.units, found.gross, found.has_missing_history) == (40, 124, True)


def test_subclass_is_the_one_whose_quota_was_printed():
    other = series(d02_03="7", d03_03="7", d30_03="7", d01_04="7")
    (found,) = book(MOVES, [BALANCE], [other, QUOTES]).details(TODAY)
    assert found.quota == D("3.1")


def test_series_that_never_matches_the_statement_is_not_used():
    wrong = series(d02_03="7", d03_03="7", d11_03="7", d30_03="7", d01_04="7")
    (found,) = book(MOVES, [BALANCE], [wrong]).details(TODAY)
    assert (found.quota_source, found.gross) == ("statement", 420)


def test_typed_entry_uses_the_quota_of_the_day_and_counts_at_cost_until_then():
    typed = move("10/03", None, None, gross="100", is_manual=True)
    (found,) = book([typed]).details(TODAY)
    assert (found.gross, found.invested, found.basis, found.units) == (100, 100, "cost", None)
    (found,) = book([typed], [], [QUOTES]).details(TODAY)
    assert (found.units, found.gross, found.basis) == (40, 124, "estimated")
    assert book([typed]).history([on("09/03"), on("10/03")])[1].net_flow == 100


def test_typed_entry_replaced_by_the_statement_does_not_count():
    typed = move("02/03", None, None, gross="200", is_manual=True, superseded=True)
    assert book([typed, *MOVES], [BALANCE]).details(TODAY)[0].invested == 300


def test_application_after_the_statement_is_added_to_it():
    typed = move("01/04", None, None, gross="50", is_manual=True)
    (found,) = book([*MOVES, typed], [BALANCE]).details(TODAY)
    assert (found.gross, found.invested, found.basis) == (470, 350, "estimated")


def test_unknown_term_has_no_tax_only_when_it_matters():
    quotes = series(d02_01="1", d01_02="1.5", d30_12="2")
    funds = book([move("02/01", "100", "1")], [], [quotes], FundTaxRule.UNKNOWN)
    assert funds.details(on("01/02"))[0].income_tax == D("11.25")
    (found,) = funds.details(on("30/12"))
    assert (found.income_tax, found.net, found.tax_source) == (None, None, None)


@pytest.mark.parametrize(
    ("rule", "days", "rate"),
    [
        ("stocks", 1, "0.15"),
        ("long_term", 180, "0.225"),
        ("long_term", 181, "0.20"),
        ("long_term", 361, "0.175"),
        ("long_term", 721, "0.15"),
        ("short_term", 900, "0.20"),
        ("exempt", 10, "0"),
    ],
)
def test_income_tax_table(rule, days, rate):
    assert tax_rate(FundTaxRule(rule), days) == D(rate)


def test_iof_table():
    assert [iof_rate(day) for day in (1, 2, 10, 15, 29, 30, 99)] == [
        *(D("0.96"), D("0.93"), D("0.66"), D("0.50"), D("0.03")),
        *(0, 0),
    ]


def test_a_fund_stops_when_the_delay_of_the_quota_is_not_normal():
    held = book(MOVES, [], [QUOTES])
    assert held.idle(on("01/03"), on("11/04")) == []
    (idle,) = held.idle(on("01/03"), on("12/04"))
    assert (idle.reason, idle.since, idle.value) == ("old_value", on("01/04"), 434)
    assert (idle.start_value, idle.moves) == (0, [(on("01/04"), 434)])
    (idle,) = held.idle(on("05/04"), on("30/04"))
    assert (idle.start_value, idle.moves) == (434, [])


def test_a_gap_already_closed_is_not_idle():
    # De 11/03 a 30/03 não houve cota: a de 30/03 trouxe todo o rendimento.
    held = book(MOVES, [], [QUOTES])
    assert held.idle(on("01/03"), on("31/03")) == []
    assert [str(day.value) for day in held.history([on("14/03"), on("29/03"), on("30/03")])] == [
        "364.00",
        "364.00",
        "420.00",
    ]


def test_a_fund_that_never_had_a_quota_is_idle_from_the_first_day():
    held = book([move("02/03", None, None, gross="500")])
    assert held.idle(on("01/03"), on("12/03")) == []
    (idle,) = held.idle(on("01/03"), on("01/04"))
    assert (idle.reason, idle.since, idle.value) == ("no_quota", on("02/03"), 500)
    assert idle.moves == [(on("02/03"), 500)]
