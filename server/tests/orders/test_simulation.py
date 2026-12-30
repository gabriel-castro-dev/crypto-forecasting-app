"""When a simulated order executes, and at which price. Dates checked by hand on a calendar."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D

import pytest

from app.market_data.models import Market, Split
from app.orders.models import PendingOrder, RejectReason, SessionBar, Side
from app.orders.simulation import (
    Closed,
    Filled,
    Happened,
    SimulatedBook,
    cash_balance,
    settle,
    traded_bars,
)
from app.portfolio.ledger import positions_at
from app.portfolio.models import Transaction, TransactionKind

ITUB4 = 1
BRASILIA = timezone(timedelta(hours=-3))


def at(day, hour, minute=0):
    """Instant in December 2026, Brasília."""
    return datetime(2026, 12, day, hour, minute, tzinfo=BRASILIA)


def row(day, open_, high=None, low=None, month=12, year=2026):
    return {
        "trade_date": date(year, month, day),
        "open": open_,
        "high": high or open_,
        "low": low or open_,
    }


def order(confirmed_at, side=Side.BUY, quantity=100, limit=None, until=date(2027, 1, 14), **more):
    values = {
        "id": "o1",
        "asset_id": ITUB4,
        "symbol": "ITUB4",
        "side": side,
        "quantity": D(quantity),
        "limit_price": None if limit is None else D(str(limit)),
        "valid_until": until,
        "confirmed_at": confirmed_at,
    }
    return PendingOrder(**values | more)


def bought(quantity, price="10", day=date(2026, 12, 1)):
    return Transaction(
        asset_id=ITUB4,
        kind=TransactionKind.BUY,
        trade_date=day,
        quantity=D(quantity),
        price=D(price),
    )


def run(
    orders, rows, now, *, market=Market.B3, transactions=(), splits=(), payouts=(), balance=10_000
):
    book = SimulatedBook("p", D(balance), D("0.03"), list(transactions), list(orders))
    bars = {ITUB4: traded_bars(market, rows, splits, now)}
    return settle(market, book, bars, {ITUB4: list(splits)}, {ITUB4: list(payouts)}, now)


# 23/12 é quarta; 24 e 25 não têm pregão; 28, 29 e 30 têm; 31 e 01/01 não; 04/01 é segunda.
WEEK = [row(22, 37), row(23, 38), row(28, 40), row(29, 41), row(30, 42)]


@pytest.mark.parametrize(
    ("confirmed_at", "executed_on", "price"),
    [
        (at(23, 3), 23, 38),  # madrugada: a abertura do próprio dia ainda não aconteceu
        (at(23, 9, 59), 23, 38),
        (at(23, 10), 28, 40),  # na abertura, o preço já é conhecido
        (at(23, 15), 28, 40),
        (at(23, 22), 28, 40),
        (at(24, 11), 28, 40),  # véspera de Natal
        (at(25, 11), 28, 40),  # feriado
        (at(26, 11), 28, 40),  # sábado
        (at(27, 23, 59), 28, 40),  # domingo
        (at(28, 10, 0), 29, 41),
    ],
)
def test_market_order_uses_the_first_open_after_the_confirmation(confirmed_at, executed_on, price):
    (filled,) = run([order(confirmed_at)], WEEK, now=at(31, 7))
    assert isinstance(filled, Filled)
    assert (filled.bar.trade_date.day, filled.price) == (executed_on, D(price))
    assert filled.bar.opens_at > confirmed_at


@pytest.mark.parametrize("side", list(Side))
@pytest.mark.parametrize("limit", [None, 1, 38, 40, 1000])
def test_no_past_price_is_ever_used(side, limit):
    """Every minute-ish of a holiday week, every kind of order, with all prices available."""
    moment = at(22, 0)
    while moment < at(31, 0):
        for action in run(
            [order(moment, side, limit=limit)], WEEK, at(31, 7), transactions=[bought(500)]
        ):
            if isinstance(action, Filled):
                assert action.bar.opens_at > moment
        moment += timedelta(minutes=47)


def test_nothing_happens_before_the_price_arrives():
    assert run([order(at(29, 22))], WEEK[:-1], now=at(30, 12)) == []


def test_costs_are_a_percentage_of_the_trade():
    (filled,) = run([order(at(27, 11))], WEEK, now=at(29, 7))
    assert filled.costs == D("1.20")  # 0,03% de R$ 4.000


def test_limit_buy_waits_for_the_price():
    rows = [row(28, 40, high=41, low=39), row(29, 39.5, low=37.8), row(30, 36)]
    (filled,) = run([order(at(27, 11), limit=38)], rows, now=at(31, 7))
    assert (filled.bar.trade_date.day, filled.price) == (29, D(38))


def test_limit_buy_gets_the_open_when_it_is_already_better():
    (filled,) = run([order(at(27, 11), limit=38)], [row(28, 36.5, low=36)], now=at(29, 7))
    assert filled.price == D("36.5")


def test_limit_sell_is_the_mirror():
    rows = [row(28, 40, high=41), row(29, 40, high=44)]
    sale = order(at(27, 11), Side.SELL, limit=43)
    (filled,) = run([sale], rows, now=at(30, 7), transactions=[bought(100)])
    assert (filled.bar.trade_date.day, filled.price) == (29, D(43))


def test_low_of_the_session_already_open_does_not_count():
    # Confirmada às 15h do dia 28, cuja mínima pode ter acontecido de manhã.
    assert run([order(at(28, 15), limit=38)], [row(28, 40, low=30)], now=at(29, 7)) == []


def test_limit_expires_only_after_its_last_session_is_known():
    limited = order(at(27, 11), limit=30, until=date(2026, 12, 29))
    assert run([limited], WEEK[:3], now=at(30, 7)) == []  # falta o pregão de 29/12
    assert run([limited], WEEK[:4], now=at(30, 7)) == [Closed("o1", "expired")]


def test_asset_that_stopped_trading_does_not_wait_forever():
    order_ = order(at(20, 11), until=date(2026, 12, 21))
    assert run([order_], [], now=at(22, 7)) == []
    assert run([order_], [], now=at(30, 7)) == [Closed("o1", "expired")]


def test_validity_without_any_session_expires():
    order_ = order(at(24, 11), limit=38, until=date(2026, 12, 25))
    assert run([order_], WEEK, now=at(28, 7)) == [Closed("o1", "expired")]


def test_cancel_before_the_open_wins_even_on_a_holiday():
    order_ = order(at(24, 9), cancel_requested_at=at(25, 18))
    assert run([order_], WEEK, now=at(29, 7)) == [Closed("o1", "cancelled")]


def test_cancel_after_the_open_is_too_late_for_a_market_order():
    (filled,) = run([order(at(27, 9), cancel_requested_at=at(28, 10, 1))], WEEK, now=at(29, 7))
    assert filled.price == 40


def test_cancel_of_a_limit_order_stops_the_next_sessions():
    order_ = order(at(27, 9), limit=38, cancel_requested_at=at(28, 15))
    assert run([order_], [row(28, 40)], now=at(29, 7)) == [Closed("o1", "cancelled")]
    assert run([order_], [row(28, 40), row(29, 35)], now=at(30, 7)) == [Closed("o1", "cancelled")]


def test_open_above_the_balance_is_refused():
    actions = run([order(at(27, 11))], WEEK, now=at(29, 7), balance=4_001)
    assert actions == [Closed("o1", "rejected", RejectReason.INSUFFICIENT_BALANCE)]
    assert isinstance(run([order(at(27, 11))], WEEK, at(29, 7), balance="4001.20")[0], Filled)


def test_two_orders_do_not_spend_the_same_money():
    orders = [order(at(27, 11)), order(at(27, 12), id="o2")]
    first, second = run(orders, WEEK, now=at(29, 7), balance=5_000)
    assert isinstance(first, Filled)
    assert second == Closed("o2", "rejected", RejectReason.INSUFFICIENT_BALANCE)


def test_sale_larger_than_the_position_is_refused():
    (refused,) = run([order(at(27, 11), Side.SELL)], WEEK, now=at(29, 7), transactions=[bought(99)])
    assert refused.reason is RejectReason.INSUFFICIENT_QUANTITY


def test_split_changes_the_position_and_undoes_the_adjusted_price():
    # 1 para 2 em 29/12: a fonte já divide por dois o preço dos dias anteriores.
    split = Split(date(2026, 12, 29), D(2))
    rows = [row(28, 20), row(29, 20.5)]
    filled, credited = run([order(at(27, 11))], rows, now=at(30, 7), splits=[split])
    assert filled.price == 40  # o preço que valia no dia
    entry = credited.transaction
    assert (entry.kind, entry.quantity, entry.trade_date.day) == ("split", 100, 29)


def test_split_without_a_price_in_the_new_scale_waits():
    # Sem o preço do dia 29, não dá para saber se os anteriores já foram divididos.
    split = Split(date(2026, 12, 29), D(2))
    held = [bought(10)]
    assert (
        run([order(at(27, 11))], [row(28, 40)], at(29, 7), splits=[split], transactions=held) == []
    )


def test_split_is_recorded_once():
    split = Split(date(2026, 12, 29), D(2))
    (happened,) = run([], WEEK, at(30, 7), splits=[split], transactions=[bought(10)])
    again = [bought(10), happened.transaction]
    assert run([], WEEK, at(30, 7), splits=[split], transactions=again) == []


def test_reverse_split_pays_the_fraction():
    # 10 para 1 com 25 unidades: 2 inteiras e meia paga pelo preço do dia.
    split = Split(date(2026, 12, 29), D("0.1"))
    actions = run([], [row(29, 41)], at(30, 7), splits=[split], transactions=[bought(25, "4")])
    entries = [action.transaction for action in actions]
    assert [(e.kind, e.quantity, e.amount) for e in entries] == [
        ("reverse_split", 2, None),
        ("reimbursement", D("0.5"), D("20.50")),
    ]


def test_reverse_split_of_less_than_one_unit_becomes_money():
    split = Split(date(2026, 12, 29), D("0.1"))
    (sold,) = run([], [row(29, 41)], at(30, 7), splits=[split], transactions=[bought(5, "4")])
    entry = sold.transaction
    assert (entry.kind, entry.quantity, entry.price) == ("sell", 5, D("4.1"))


def test_split_cancels_a_limit_written_in_the_old_price():
    split = Split(date(2026, 12, 29), D(2))
    limited = order(at(27, 11), limit=38)
    actions = run([limited], [row(28, 20), row(29, 20)], at(30, 7), splits=[split])
    assert actions == [Closed("o1", "rejected", RejectReason.SPLIT)]


def paid(gross="1.00", net="0.825", kind="jcp", record=date(2026, 12, 22), on=date(2026, 12, 29)):
    return {
        "kind": kind,
        "status": "paid",
        "gross_per_unit": D(gross),
        "net_per_unit": net and D(net),
        "record_date": record,
        "payment_date": on,
    }


def test_payout_is_paid_for_what_was_held_on_the_record_date():
    held = [bought(100), bought(900, day=date(2026, 12, 23))]
    (happened,) = run([], [], at(30, 7), transactions=held, payouts=[paid()])
    entry = happened.transaction
    assert (entry.kind, entry.quantity, entry.amount) == ("jcp", 100, D("82.50"))
    assert run([], [], at(30, 7), transactions=[*held, entry], payouts=[paid()]) == []


def test_payout_waits_for_the_payment_and_unknown_tax_enters_in_full():
    assert run([], [], at(28, 7), transactions=[bought(100)], payouts=[paid()]) == []
    (happened,) = run(
        [], [], at(30, 7), transactions=[bought(100)], payouts=[paid(net=None, kind="other")]
    )
    assert happened.transaction.amount == 100


def utc(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)


def test_crypto_executes_at_the_next_utc_day_with_fractions():
    order_ = order(utc(26, 23, 59), quantity="0.25")
    rows = [row(26, 2900), row(27, 2964.18)]
    (filled,) = run([order_], rows, now=utc(27, 0, 6), market=Market.CRYPTO)
    assert (filled.bar.opens_at, filled.price) == (utc(27, 0), D("2964.18"))
    late = order(utc(27, 0), quantity="0.25")
    assert run([late], rows, now=utc(27, 0, 6), market=Market.CRYPTO) == []


def test_open_crypto_candle_fills_but_never_expires_an_order():
    limited = order(utc(26, 12), quantity=1, limit=2800, until=date(2026, 12, 27))
    today = [row(27, 2900, low=2850)]
    assert run([limited], today, utc(27, 0, 6), market=Market.CRYPTO) == []
    reached = [row(27, 2900, low=2790)]
    (filled,) = run([limited], reached, utc(27, 0, 6), market=Market.CRYPTO)
    assert filled.price == 2800
    closed = [*today, row(28, 2900)]
    assert run([limited], closed, utc(28, 0, 6), market=Market.CRYPTO) == [Closed("o1", "expired")]


def test_what_happened_adds_up():
    """R$ 10.000: compra 100 a 40, recebe R$ 82,50 e vende 50 a 42."""
    book = [bought(100, "40")]
    book += [a.transaction for a in run([], [], at(30, 7), transactions=book, payouts=[paid()])]
    (sale,) = run([order(at(29, 22), Side.SELL, 50)], WEEK, at(31, 7), transactions=book)
    book.append(sale.transaction)
    assert cash_balance(D(10_000), book) == D("8181.87")  # 6.000 + 82,50 + 2.100 − 0,63
    assert positions_at(book)[ITUB4].quantity == 50
    assert isinstance(sale.bar, SessionBar) and not isinstance(sale, Happened)
