"""Received and announced payouts, from the file and from the announcements."""

from dataclasses import replace
from datetime import date
from decimal import Decimal as D

from test_ledger import entry

from app.portfolio.income import build_income
from app.portfolio.models import TransactionSource

ASSETS = {
    1: {"symbol": "ITUB4", "asset_class": "stock"},
    2: {"symbol": "ITUB3", "asset_class": "stock"},
    3: {"symbol": "KNCR11", "asset_class": "fii"},
}


def payout(kind, gross, record, paid, status="paid", net=None, tax_status="exempt"):
    return {
        "kind": kind,
        "status": status,
        "gross_per_unit": D(gross),
        "net_per_unit": D(net or gross) if tax_status != "unknown" else None,
        "tax_status": tax_status,
        "record_date": record,
        "payment_date": paid,
    }


def credit(kind, day, quantity, price, amount, asset_id=1):
    row = entry(kind, 1, quantity, price, asset_id=asset_id, amount=D(amount))
    return replace(row, trade_date=day, source=TransactionSource.MOVEMENTS)


def test_units_of_the_record_date_decide_the_amount():
    transactions = [entry("buy", 5, "100", "30"), entry("sell", 20, "60", "30")]
    announced = payout(
        "jcp", "0.355", date(2026, 1, 19), date(2026, 2, 10), "announced", "0.292875", "estimated"
    )
    later = payout("dividend", "1", date(2026, 1, 20), None, "announced")
    before = payout("dividend", "9", date(2026, 1, 2), date(2026, 1, 15))
    jcp, dividend = build_income(transactions, ASSETS, {1: [announced, later, before]}, [])
    # 100 × 0,355 = 35,50; menos 17,5% = 29,29. É o exemplo do mockup de proventos.
    assert (jcp.gross_amount, jcp.net_amount, jcp.status) == (D("35.50"), D("29.29"), "announced")
    assert jcp.accrual_date == date(2026, 1, 20)
    assert (dividend.quantity, dividend.net_amount, dividend.payment_date) == (D(40), D(40), None)


def test_money_from_the_file_replaces_the_estimate():
    transactions = [
        entry("buy", 5, "100", "30"),
        credit("jcp", date(2026, 2, 11), "100", "0.36", "29.29"),
        credit("dividend", date(2026, 2, 11), "100", "0.5", "50"),
    ]
    payouts = [
        payout("dividend", "0.5", date(2026, 1, 19), date(2026, 2, 10)),
        payout("jcp", "0.355", date(2026, 1, 19), date(2026, 2, 10), "paid", "0.29", "estimated"),
        # Dentro do período do arquivo e fora dele: não foi creditado.
        payout("dividend", "7", date(2026, 1, 19), date(2026, 3, 10)),
        # Depois do arquivo: vale a estimativa.
        payout("dividend", "0.1", date(2026, 1, 19), date(2026, 5, 10)),
    ]
    period = (date(2026, 1, 1), date(2026, 3, 31))
    entries = build_income(transactions, ASSETS, {1: payouts}, [period])
    assert sorted((e.kind, e.net_amount, e.gross_amount, e.tax_status) for e in entries) == [
        ("dividend", D(10), D(10), "exempt"),
        ("dividend", D(50), D(50), "reported"),
        ("jcp", D("29.29"), D(36), "reported"),
    ]
    assert {e.accrual_date for e in entries} == {date(2026, 1, 20)}


def test_file_alone_is_enough():
    rows = [credit("income", date(2026, 2, 13), "50", "1.05", "52.50", asset_id=3)]
    (entry_,) = build_income(rows, ASSETS, {}, [])
    assert (entry_.kind, entry_.known_amount, entry_.accrual_date) == (
        "fii_income",
        D("52.50"),
        date(2026, 2, 13),
    )


def test_unknown_tax_keeps_the_gross_amount():
    transactions = [entry("buy", 5, "10", "30")]
    other = payout(
        "other", "1.84", date(2026, 1, 19), date(2026, 2, 1), "announced", tax_status="unknown"
    )
    (entry_,) = build_income(transactions, ASSETS, {1: [other]}, [])
    assert (entry_.net_amount, entry_.known_amount) == (None, D("18.40"))


def test_dividends_above_the_monthly_limit_pay_ten_percent_on_the_total():
    transactions = [entry("buy", 5, "1000", "30"), entry("buy", 5, "1000", "30", asset_id=2)]

    def pay(per_unit, month):
        return payout("dividend", per_unit, date(2026, 1, 19), date(2026, month, 10))

    # Fevereiro: 30 mil + 25 mil da mesma empresa. Março: 50 mil exatos, sem imposto.
    entries = build_income(
        transactions, ASSETS, {1: [pay("30", 2), pay("50", 3)], 2: [pay("25", 2)]}, []
    )
    assert sorted((e.payment_date.month, e.net_amount, e.tax_status) for e in entries) == [
        (2, D(22500), "estimated"),
        (2, D(27000), "estimated"),
        (3, D(50000), "exempt"),
    ]
