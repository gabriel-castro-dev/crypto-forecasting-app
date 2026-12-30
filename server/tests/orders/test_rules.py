"""Lots, quantity and the summary sentence, with values worked out by hand."""

from decimal import Decimal as D

import pytest

from app.market_data.models import Market
from app.orders.executors import money_text, too_many_units
from app.orders.rules import broker_lots, quantity_for

ITUB4 = {"symbol": "ITUB4", "asset_class": "stock"}


@pytest.mark.parametrize(
    ("quantity", "kind", "lots"),
    [
        (100, "standard", [("ITUB4", 100)]),
        (300, "standard", [("ITUB4", 300)]),
        (50, "fractional", [("ITUB4F", 50)]),
        # O mercado fracionário aceita só de 1 a 99: 150 são duas ordens na corretora.
        (150, "mixed", [("ITUB4", 100), ("ITUB4F", 50)]),
    ],
)
def test_stock_lots(quantity, kind, lots):
    assert broker_lots(ITUB4, D(quantity)) == (kind, lots)


@pytest.mark.parametrize("asset_class", ["fii", "etf", "bdr"])
def test_the_others_trade_one_by_one(asset_class):
    asset = {"symbol": "KNCR11", "asset_class": asset_class}
    assert broker_lots(asset, D(7)) == ("standard", [("KNCR11", 7)])


def test_quantity_for_an_amount_includes_the_costs():
    assert quantity_for(D("3843.15"), D("38.42"), D("0.03"), Market.B3) == 99
    assert quantity_for(D("3843.16"), D("38.42"), D("0.03"), Market.B3) == 100
    assert quantity_for(D(100), D("2964.18"), D("0.1"), Market.CRYPTO) == D("0.03370244")
    assert quantity_for(D(10), D("38.42"), D("0.03"), Market.B3) == 0


def test_texts_of_the_design():
    assert money_text(D("1204"), Market.B3) == "R$ 1.204,00"
    assert money_text(D("0.5"), Market.CRYPTO) == "US$ 0,50"
    assert too_many_units(D("200.00000000"), "ITUB4") == "Você tem 200 ITUB4. Informe até 200."
    assert too_many_units(D(0), "ITUB4") == "Você não tem ITUB4."
