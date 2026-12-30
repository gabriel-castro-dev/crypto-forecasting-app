"""Sales of each month against the limit, with values worked out by hand."""

from datetime import date
from decimal import Decimal as D

import pytest

from app.portfolio.models import Transaction, TransactionKind
from app.portfolio.sales_tax import LeftOut, SalesWarning, TaxGroup, open_deadline, sales_by_month

STOCK, FII, ETF, BDR, UNIT, CRYPTO, OTHER_STOCK = range(1, 8)
ASSETS = {
    STOCK: {"symbol": "WEGE3", "asset_class": "stock"},
    FII: {"symbol": "KNCR11", "asset_class": "fii"},
    ETF: {"symbol": "BOVA11", "asset_class": "etf"},
    BDR: {"symbol": "AAPL34", "asset_class": "bdr"},
    UNIT: {"symbol": "KLBN11", "asset_class": "stock"},
    CRYPTO: {"symbol": "BTCUSDT", "asset_class": "crypto"},
    OTHER_STOCK: {"symbol": "ITUB4", "asset_class": "stock"},
}
TODAY = date(2026, 8, 10)
COMMON = TaxGroup.COMMON


def entry(kind, asset_id, month, day, quantity, price, **extra):
    return Transaction(
        asset_id=asset_id,
        kind=TransactionKind(kind),
        trade_date=date(2026, month, day),
        quantity=D(quantity),
        price=None if price is None else D(price),
        **extra,
    )


def buy(*args, **extra):
    return entry("buy", *args, **extra)


def sell(*args, **extra):
    return entry("sell", *args, **extra)


def months(*entries, today=TODAY):
    return {m.month: m for m in sales_by_month(entries, ASSETS, today)}


def amounts(group):
    return group.result, group.losses_used, group.gain_after_losses, group.loss_balance


def test_limit_and_losses_month_by_month():
    """The table of docs/fases/2026-12-30-fase-6-mudancas-e-imposto.md."""
    account = months(
        buy(STOCK, 1, 5, "1000", "10.50"),
        buy(OTHER_STOCK, 1, 5, "1000", "18"),
        buy(OTHER_STOCK, 5, 5, "1", "17000.01"),
        buy(FII, 1, 5, "10", "110"),
        buy(ETF, 1, 5, "10", "70"),
        sell(STOCK, 3, 10, "1000", "10"),  # 10.000 − 10.500
        sell(OTHER_STOCK, 4, 10, "1000", "20"),  # 20.000 − 18.000
        sell(OTHER_STOCK, 5, 11, "1", "20000.01"),  # 20.000,01 − 17.000,01
        sell(FII, 6, 10, "10", "100"),  # 1.000 − 1.100
        sell(ETF, 7, 10, "10", "100"),  # 1.000 − 700
    )
    march, april, may = account["2026-03"], account["2026-04"], account["2026-05"]
    assert march.stock_sales == 10000 and march.is_within_limit
    assert amounts(march.groups[COMMON]) == (-500, 0, 0, 500)

    assert april.stock_sales == 20000 and april.is_within_limit
    assert (april.stock_result, april.gain_within_limit) == (2000, 2000)
    assert amounts(april.groups[COMMON]) == (None, 0, 0, 500)

    assert may.stock_sales == D("20000.01") and not may.is_within_limit
    assert (may.stock_result, may.gain_within_limit) == (3000, 0)
    assert amounts(may.groups[COMMON]) == (3000, 500, 2500, 0)

    june, july = account["2026-06"], account["2026-07"]
    assert amounts(june.groups[TaxGroup.FII]) == (-100, 0, 0, 100)
    assert amounts(june.groups[COMMON]) == (None, 0, 0, 0)
    assert amounts(july.groups[COMMON]) == (300, 0, 300, 0)
    assert july.groups[TaxGroup.FII].loss_balance == 100


def test_loss_does_not_go_back_and_is_used_little_by_little():
    account = months(
        buy(ETF, 1, 5, "40", "100"),
        sell(ETF, 2, 10, "10", "130"),  # +300, antes do prejuízo
        sell(ETF, 3, 10, "10", "50"),  # −500
        sell(ETF, 4, 10, "10", "120"),  # +200
        sell(ETF, 5, 10, "10", "140"),  # +400: só faltam 300 de prejuízo
    )
    assert amounts(account["2026-02"].groups[COMMON]) == (300, 0, 300, 0)
    assert amounts(account["2026-04"].groups[COMMON]) == (200, 200, 0, 300)
    assert amounts(account["2026-05"].groups[COMMON]) == (400, 300, 100, 0)


def test_etf_and_bdr_do_not_count_for_the_limit_nor_have_it():
    may = months(
        buy(STOCK, 1, 5, "100", "10"),
        buy(ETF, 1, 5, "1000", "28"),
        buy(BDR, 1, 5, "10", "50"),
        sell(STOCK, 5, 4, "100", "12"),  # +200, dentro do limite
        sell(ETF, 5, 5, "1000", "30"),  # +2.000
        sell(BDR, 5, 6, "10", "40"),  # −100
    )["2026-05"]
    assert (may.stock_sales, may.gain_within_limit) == (1200, 200)
    common = may.groups[COMMON]
    assert (common.sales, common.sales_count, common.calculated_count) == (31600, 3, 3)
    assert common.gain_after_losses == 1900
    assert may.warnings == {SalesWarning.ETF_TYPE_UNKNOWN}
    assert may.is_complete


def test_fees_change_the_result_but_not_the_amount_sold():
    may = months(
        buy(STOCK, 1, 5, "1000", "15", costs=D("10")),
        sell(STOCK, 5, 4, "1000", "20", costs=D("5")),
    )["2026-05"]
    assert (may.stock_sales, may.stock_result) == (20000, 4985)
    assert may.is_within_limit


def test_rounded_unit_price_does_not_cross_the_limit():
    # O arquivo diz 3 por R$ 20.000,00; o preço por unidade é guardado com 8 casas.
    may = months(buy(STOCK, 1, 5, "3", "10"), sell(STOCK, 5, 4, "3", "6666.66666667"))["2026-05"]
    assert may.stock_sales == 20000
    assert may.is_within_limit


@pytest.mark.parametrize(
    ("before", "sale", "reason"),
    [
        (
            [entry("initial_position", STOCK, 1, 5, "10", None)],
            sell(STOCK, 5, 4, "10", "20"),
            LeftOut.UNKNOWN_COST,
        ),
        ([buy(STOCK, 1, 5, "4", "10")], sell(STOCK, 5, 4, "10", "20"), LeftOut.MISSING_HISTORY),
        ([], sell(STOCK, 5, 4, "10", "20"), LeftOut.MISSING_HISTORY),
        (
            [buy(STOCK, 1, 5, "50", "10"), buy(STOCK, 5, 4, "10", "19")],
            sell(STOCK, 5, 4, "10", "20"),
            LeftOut.POSSIBLE_DAY_TRADE,
        ),
        ([buy(UNIT, 1, 5, "10", "10")], sell(UNIT, 5, 4, "10", "20"), LeftOut.UNIT),
    ],
)
def test_sale_left_out_counts_as_sold_but_never_as_zero_result(before, sale, reason):
    may = months(*before, sale)["2026-05"]
    assert [(s.transaction, s.left_out, s.amount) for s in may.not_calculated] == [
        (sale, reason, 200)
    ]
    assert (may.stock_sales, may.stock_result) == (200, None)
    common = may.groups[COMMON]
    assert (common.sales_count, common.calculated_count, common.result) == (1, 0, None)
    assert not may.is_complete


def test_sale_of_a_symbol_nobody_recognized_is_listed():
    pending = sell(None, 5, 4, "10", "9.5", source_symbol="SNAG11")
    may = months(pending)["2026-05"]
    assert [(s.left_out, s.amount) for s in may.not_calculated] == [(LeftOut.UNKNOWN_ASSET, 95)]
    # Sem saber o tipo, não entra em nenhum total.
    assert may.stock_sales == 0
    assert [g.sales_count for g in may.groups.values()] == [0, 0]


def test_events_between_purchase_and_sale():
    may = months(
        buy(STOCK, 1, 5, "100", "20"),
        entry("split", STOCK, 2, 5, "100", None),  # 200 a 10
        entry("reverse_split", STOCK, 3, 5, "20", None),  # 20 a 100
        entry("bonus", STOCK, 4, 6, "5", "20"),  # 2.100 / 25 = 84
        sell(STOCK, 5, 4, "25", "90"),
    )["2026-05"]
    assert may.stock_result == 150
    assert may.warnings == set()


def test_bonus_without_cost_is_pointed_out_until_the_position_ends():
    account = months(
        buy(STOCK, 1, 5, "10", "11"),
        entry("bonus", STOCK, 2, 5, "1", None),
        sell(STOCK, 5, 4, "11", "20"),
        buy(STOCK, 6, 5, "10", "11"),
        sell(STOCK, 7, 6, "10", "20"),
    )
    assert account["2026-05"].warnings == {SalesWarning.BONUS_WITHOUT_COST}
    assert account["2026-07"].warnings == set()


def test_months_without_sales_and_crypto():
    account = months(
        buy(STOCK, 6, 5, "10", "11"),
        buy(CRYPTO, 5, 5, "1", "90000"),
        sell(CRYPTO, 7, 5, "1", "95000"),
    )
    assert list(account) == ["2026-06", "2026-07", "2026-08"]
    assert [m.is_closed for m in account.values()] == [True, True, False]
    assert all(m.groups[COMMON].sales_count == 0 and m.is_complete for m in account.values())
    assert months() == {}


def gain_in(month, asset_id=ETF):
    return [buy(asset_id, 1, 5, "1000", "20"), sell(asset_id, month, 6, "1000", "30")]


def deadline_on(day, *entries):
    return open_deadline(sales_by_month(entries, ASSETS, day), day)


def test_deadline_is_the_last_banking_day_of_the_next_month():
    account = months(*gain_in(4))
    # 31/05/2026 é domingo.
    assert account["2026-04"].payment_deadline == date(2026, 5, 29)
    assert account["2026-05"].payment_deadline is None
    # Em 31/12 não há expediente bancário.
    november = months(*gain_in(11), today=date(2026, 12, 1))["2026-11"]
    assert november.payment_deadline == date(2026, 12, 30)


def test_open_deadline_only_between_the_end_of_the_month_and_the_last_day():
    sales = gain_in(4)
    assert deadline_on(date(2026, 4, 30), *sales) is None
    found = deadline_on(date(2026, 5, 29), *sales)
    assert (found.month, found.groups_with_gain) == ("2026-04", [COMMON])
    assert deadline_on(date(2026, 5, 30), *sales) is None
    # Dezembro vence em janeiro.
    december = deadline_on(date(2027, 1, 4), *gain_in(12, FII))
    assert (december.month, december.payment_deadline) == ("2026-12", date(2027, 1, 29))
    assert december.groups_with_gain == [TaxGroup.FII]


def test_gain_above_the_limit_is_told_apart_from_gain_in_etf():
    assert deadline_on(date(2026, 5, 4), *gain_in(4, STOCK)).has_gain_above_limit
    assert not deadline_on(date(2026, 5, 4), *gain_in(4, ETF)).has_gain_above_limit
