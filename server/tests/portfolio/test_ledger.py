"""Average price and quantity, against values worked out by hand."""

from datetime import date
from decimal import Decimal as D

import pytest

from app.market_data.calendar import settlement_date, trade_date_of
from app.portfolio.ledger import positions_at, walk
from app.portfolio.models import Transaction, TransactionKind, TransactionSource


def entry(kind, day, quantity, price=None, **extra):
    return Transaction(
        asset_id=extra.pop("asset_id", 1),
        kind=TransactionKind(kind),
        trade_date=date(2026, 1, day),
        quantity=D(quantity),
        price=None if price is None else D(price),
        **extra,
    )


def position(*entries):
    return positions_at(entries)[1]


def test_average_price_includes_costs_and_sale_keeps_it():
    held = position(
        entry("buy", 5, "100", "10", costs=D("5")),  # 1.005
        entry("buy", 6, "100", "12", costs=D("5")),  # 1.205; total 2.210 / 200 = 11,05
        entry("sell", 7, "50", "15", costs=D("3")),  # 50 × (15 − 11,05) − 3 = 194,50
    )
    assert held.quantity == 150
    assert held.average_price == D("11.05")
    assert held.realized == D("194.50")


@pytest.mark.parametrize(
    ("event", "quantity", "average"),
    [
        (entry("split", 6, "100"), "200", "10"),  # 1 vira 2: 100 creditadas
        (entry("reverse_split", 6, "10"), "10", "200"),  # 10 viram 1
        (entry("bonus", 6, "10"), "110", "18.18"),  # sem custo informado
        (entry("bonus", 6, "10", "9"), "110", "19"),  # 2.000 + 90 = 2.090 / 110
        (entry("amortization", 6, "100", amount=D("150")), "100", "18.5"),
    ],
)
def test_corporate_events(event, quantity, average):
    held = position(entry("buy", 5, "100", "20"), event)
    assert held.quantity == D(quantity)
    assert round(held.average_price, 2) == D(average)


def test_informed_position_replaces_what_came_before():
    # "Já tenho 200" e depois o histórico importado não podem virar 400.
    held = position(
        entry("buy", 5, "200", "10"),
        entry("initial_position", 9, "200", "11"),
        entry("buy", 12, "10", "11"),
    )
    assert (held.quantity, held.average_price) == (D(210), D(11))


def test_position_report_opens_only_assets_without_history():
    report = {"source": TransactionSource.POSITION}
    assert position(entry("initial_position", 9, "50", **report)).quantity == 50
    assert position(entry("initial_position", 9, "50", **report)).average_price is None
    # Com história, a diferença precisa aparecer, e não ser coberta pelo relatório.
    held = position(entry("buy", 5, "40", "10"), entry("initial_position", 9, "50", **report))
    assert (held.quantity, held.average_price) == (D(40), D(10))


def test_selling_more_than_known_is_flagged_and_never_negative():
    held = position(entry("sell", 5, "10", "40"), entry("buy", 6, "10", "45"))
    assert held.has_missing_history
    assert (held.quantity, held.average_price, held.realized) == (D(10), D(45), D(0))


def test_adjustment_uses_the_current_average():
    held = position(entry("buy", 5, "180", "10"), entry("adjustment", 6, "20"))
    assert (held.quantity, held.average_price) == (D(200), D(10))
    held = position(entry("buy", 5, "180", "10"), entry("adjustment", 6, "-30"))
    assert (held.quantity, held.average_price) == (D(150), D(10))


def test_day_trade_and_unrecognized_symbol():
    entries = [entry("sell", 5, "100", "12"), entry("buy", 5, "100", "10")]
    held = position(*entries, entry("buy", 5, "7", "1", asset_id=None, source_symbol="ELET3"))
    assert (held.quantity, held.realized, held.has_missing_history) == (D(0), D(200), False)


def test_position_on_a_past_day():
    entries = [entry("buy", 5, "100", "10"), entry("sell", 7, "100", "12")]
    assert positions_at(entries, date(2026, 1, 6))[1].quantity == 100


@pytest.mark.parametrize(
    ("traded", "settled"),
    [
        (date(2023, 12, 27), date(2024, 1, 2)),  # sem pregão em 29/12 e 01/01
        (date(2026, 12, 28), date(2026, 12, 30)),
        (date(2019, 5, 2), date(2019, 5, 7)),  # D+3
        (date(2019, 5, 24), date(2019, 5, 29)),
        (date(2019, 5, 27), date(2019, 5, 29)),
    ],
)
def test_settlement(traded, settled):
    assert settlement_date(traded) == settled


def test_trade_date_undoes_settlement():
    assert trade_date_of(date(2024, 1, 2)) == date(2023, 12, 27)
    assert trade_date_of(date(2019, 5, 7)) == date(2019, 5, 2)


def sale_results(*entries):
    return [s.realized for s in walk(entries) if s.transaction.kind is TransactionKind.SELL]


def test_each_sale_has_its_own_result():
    assert sale_results(
        entry("buy", 5, "100", "10"),
        entry("sell", 6, "50", "12", costs=D("3")),  # 50 × 2 − 3
        entry("split", 7, "50"),  # 50 viram 100, a 5 cada
        entry("sell", 8, "100", "4"),  # 100 × (4 − 5)
    ) == [D("97"), D("-100")]


def test_sale_without_a_known_cost_has_no_result_instead_of_zero():
    without_price = entry("initial_position", 5, "100", None)
    assert sale_results(without_price, entry("sell", 6, "50", "12")) == [None]
    assert sale_results(entry("sell", 6, "50", "12")) == [None]
    # Só 10 das 50 têm custo: o resultado da venda inteira não é conhecido.
    partial = [entry("buy", 5, "10", "10"), entry("sell", 6, "50", "12")]
    assert sale_results(*partial) == [None]
    assert position(*partial).realized == 20
