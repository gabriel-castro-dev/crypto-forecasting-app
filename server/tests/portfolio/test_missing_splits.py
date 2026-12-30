"""Splits the exchange announced and the portfolio does not have."""

from datetime import date
from decimal import Decimal as D

import pytest

from app.market_data.models import AnnouncedSplit, SplitKind
from app.portfolio.models import Transaction, TransactionKind, TransactionSource
from app.portfolio.splits import find_missing_splits

TODAY = date(2026, 12, 30)
EX_DATE = date(2026, 6, 10)


def entry(kind, day, quantity, **extra):
    price = D(10) if kind in ("buy", "sell") else None
    values = {"price": price} | extra
    return Transaction(
        asset_id=1, kind=TransactionKind(kind), trade_date=day, quantity=D(quantity), **values
    )


def split(ratio="2", ex_date=EX_DATE, kind="split"):
    return AnnouncedSplit(SplitKind(kind), ex_date, D(ratio))


BOUGHT = entry("buy", date(2026, 1, 5), 100)


def missing(*transactions, splits=(split(),)):
    found = find_missing_splits(transactions, {1: splits}, TODAY)
    return [(m.quantity_before, m.quantity_after, m.entry_quantity) for m in found]


@pytest.mark.parametrize(
    ("announced", "held", "expected"),
    [
        (split("2"), 100, (100, 200, 100)),
        (split("0.1", kind="reverse_split"), 105, (105, 10, 10)),
        (split("0.066666666670", kind="reverse_split"), 150, (150, 10, 10)),
        (split("1.333333333330", kind="bonus"), 300, (300, 400, 100)),
    ],
)
def test_quantities_of_each_kind(announced, held, expected):
    assert missing(entry("buy", date(2026, 1, 5), held), splits=[announced]) == [expected]


def test_entry_of_the_split_ends_the_warning_whenever_it_is_dated():
    for day in (date(2026, 6, 9), EX_DATE, date(2026, 6, 12), TODAY):
        assert missing(BOUGHT, entry("split", day, 100)) == []
    # Outro evento, de meses antes ou no sentido contrário, não serve.
    assert missing(BOUGHT, entry("split", date(2026, 3, 2), 100)) == [(200, 400, 200)]
    assert missing(BOUGHT, entry("reverse_split", date(2026, 6, 12), 10)) == [(100, 200, 100)]


def test_one_entry_answers_for_one_split_and_the_oldest_comes_first():
    two = [split("3", ex_date=date(2026, 9, 1)), split()]
    assert missing(BOUGHT, splits=two) == [(100, 200, 100)]
    assert missing(BOUGHT, entry("split", EX_DATE, 100), splits=two) == [(200, 600, 400)]


def test_what_did_not_reach_the_person_is_silent():
    assert missing(entry("buy", EX_DATE, 100)) == []  # comprou já na quantidade nova
    assert missing(BOUGHT, entry("sell", date(2026, 3, 2), 100)) == []
    assert missing(BOUGHT, splits=[split(ex_date=date(2027, 1, 4))]) == []  # só anunciado
    # 3% de 10 cotas não chega a uma: vira dinheiro.
    assert missing(entry("buy", date(2026, 1, 5), 10), splits=[split("1.03", kind="bonus")]) == []


def test_quantity_informed_afterwards_already_counts_it():
    for kind in ("initial_position", "adjustment"):
        assert missing(BOUGHT, entry(kind, date(2026, 7, 1), 200)) == []
        assert missing(entry(kind, date(2026, 1, 5), 100)) == [(100, 200, 100)]
    # Com história anterior, a Posição da B3 só confere: a quantidade continua a antiga.
    position = entry("initial_position", date(2026, 7, 1), 200, source=TransactionSource.POSITION)
    assert missing(BOUGHT, position) == [(100, 200, 100)]


def test_sale_of_the_new_units_does_not_hide_the_split():
    assert missing(BOUGHT, entry("sell", date(2026, 7, 1), 200)) == [(100, 200, 100)]
