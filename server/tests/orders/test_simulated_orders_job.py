"""The job around the simulation: what it reads, what stops it and what does not."""

from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal as D

import pytest
from postgrest.exceptions import APIError
from test_simulation import ITUB4, at, bought, order, paid, row

from app.ingestion.simulated_orders import settle_simulations
from app.market_data.models import Market, Split
from app.orders.simulation import Filled, SimulatedBook
from app.portfolio.models import TransactionKind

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


class FakePayouts:
    def __init__(self, answer):
        self.answer = answer

    def list_for(self, _assets):
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def book(name, orders=(), transactions=()):
    return SimulatedBook(name, D(10_000), D("0.03"), list(transactions), list(orders))


def run(simulations, read_bars=lambda *_: [row(28, 40)], **sources):
    return settle_simulations(Market.B3, simulations, FakeAssets(), read_bars, NOW, **sources)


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
    run(simulations, splits={ITUB4: [Split(date(2026, 12, 28), D(2))]})
    assert simulations.applied[0][1].transaction.quantity == 10


def test_unreadable_asset_postpones_only_the_portfolios_that_have_it():
    simulations = FakeSimulations(
        book("a", [order(at(27, 11)), order(at(27, 11), asset_id=VALE3, symbol="VALE3")]),
        book("b", [order(at(27, 11), asset_id=VALE3, symbol="VALE3")]),
    )

    def read(_asset_id, symbol, _start):
        if symbol == "ITUB4":
            raise RuntimeError("fora do ar")
        return [row(28, 40)]

    report = run(simulations, read)
    assert [portfolio for portfolio, _ in simulations.applied] == ["b"]
    assert report.failed == 1


def test_orders_do_not_wait_for_the_payouts_table():
    simulations = FakeSimulations(book("a", [order(at(27, 11))], [bought(10)]))
    missing = FakePayouts(APIError({"code": "PGRST205"}))
    assert run(simulations, payouts_source=missing).stored == 1


def test_payout_of_something_already_sold_is_received():
    sale = replace(bought(10), kind=TransactionKind.SELL, trade_date=date(2026, 12, 23))
    simulations = FakeSimulations(book("a", transactions=[bought(10), sale]))
    payout = paid(on=date(2026, 12, 28))
    run(simulations, payouts_source=FakePayouts({ITUB4: [payout]}))
    ((_, action),) = simulations.applied
    assert action.transaction.amount == D("8.25")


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
