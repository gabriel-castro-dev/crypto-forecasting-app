"""The job around the simulation: what it reads, what stops it and what does not."""

from datetime import date, datetime, timezone
from decimal import Decimal as D

import pytest
from test_simulation import ITUB4, at, bought, order, row

from app.ingestion.simulated_orders import settle_simulations
from app.market_data.models import Market, MarketDataError, Split
from app.orders.simulation import Filled, SimulatedBook

NOW = datetime(2026, 12, 29, 10, tzinfo=timezone.utc)
VALE3 = 2


class FakeSimulations:
    def __init__(self, *books):
        self._books, self.applied = books, []

    def books(self, _market):
        return iter(self._books)

    def apply(self, portfolio_id, action):
        self.applied.append((portfolio_id, action))
        return True


class FakeAssets:
    def find_by_ids(self, ids):
        names = {ITUB4: "ITUB4", VALE3: "VALE3"}
        return [{"id": i, "symbol": names[i], "asset_class": "stock"} for i in sorted(ids)]


class FakeSplits:
    def __init__(self, **splits):
        self.splits = splits

    def fetch_splits(self, symbol, _start):
        found = self.splits.get(symbol, [])
        if isinstance(found, Exception):
            raise found
        return found


def book(name, orders=(), transactions=()):
    return SimulatedBook(name, D(10_000), D("0.03"), list(transactions), list(orders))


def run(simulations, read_bars=lambda *_: [row(28, 40)], splits=FakeSplits()):
    return settle_simulations(
        Market.B3, simulations, FakeAssets(), read_bars, NOW, splits_source=splits
    )


def test_fills_and_reads_only_what_is_needed():
    asked = []

    def read(*arguments):
        asked.append(arguments)
        return [row(28, 40)]

    simulations = FakeSimulations(
        book("a", [order(at(27, 11))]),
        book("b", transactions=[bought(10)]),
        book("vazia"),
    )
    report = run(simulations, read)
    ((portfolio, action),) = simulations.applied
    assert portfolio == "a" and isinstance(action, Filled) and action.price == 40
    assert (report.portfolios, report.stored, report.failed) == (2, 1, 0)
    assert asked == [(ITUB4, "ITUB4", date(2026, 12, 26))]


def test_split_of_something_held_is_applied_without_any_order():
    simulations = FakeSimulations(book("a", transactions=[bought(10)]))
    run(simulations, splits=FakeSplits(ITUB4=[Split(date(2026, 12, 28), D(2))]))
    assert simulations.applied[0][1].transaction.quantity == 10


def test_unreadable_asset_postpones_only_the_portfolios_that_have_it():
    simulations = FakeSimulations(
        book("a", [order(at(27, 11), asset_id=VALE3, symbol="VALE3")], [bought(10)]),
        book("b", [order(at(27, 11), asset_id=VALE3, symbol="VALE3")]),
    )
    report = run(simulations, splits=FakeSplits(ITUB4=MarketDataError("fora do ar")))
    assert [portfolio for portfolio, _ in simulations.applied] == ["b"]
    assert report.failed == 1


@pytest.mark.parametrize("message", ["saldo 1234,56"])
def test_a_portfolio_that_fails_does_not_stop_the_others_nor_leak_values(message, caplog):
    class Failing(FakeSimulations):
        def apply(self, portfolio_id, action):
            if portfolio_id == "a":
                raise RuntimeError(message)
            return super().apply(portfolio_id, action)

    simulations = Failing(book("a", [order(at(27, 11))]), book("b", [order(at(27, 11))]))
    report = run(simulations)
    assert (report.stored, report.failed) == (1, 1)
    assert message not in caplog.text
