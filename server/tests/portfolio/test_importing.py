"""What an import adds, what it recognizes as repeated and what it asks the person."""

from dataclasses import replace
from datetime import date
from decimal import Decimal as D

from b3_files import movements, position, trade
from test_ledger import entry

from app.portfolio.b3_statement import read_statement
from app.portfolio.importing import find_differences, plan_import
from app.portfolio.ledger import positions_at
from app.portfolio.models import TransactionSource

TODAY = date(2026, 12, 30)
ASSETS = {"WEGE3": 1, "ITUB4": 2, "AXIA3": 3}


def moved(*rows):
    return read_statement("m.xlsx", movements(*rows), TODAY)


def held(day="2026-12-30", **quantities):
    return read_statement(f"posicao-{day}.xlsx", position(**quantities), TODAY)


def saved(plan):
    """Transactions as they come back from the database."""
    rows = [*plan.new, *plan.pending]
    return [replace(t, id=f"file-{i}") for i, t in enumerate(rows)]


def typed(quantity, day, kind="buy", **extra):
    transaction = entry(kind, 1, quantity, "45", **extra)
    return replace(transaction, id=f"typed-{quantity}-{day}", trade_date=date(2026, 12, day))


def test_importing_the_same_file_again_adds_nothing():
    rows = [trade("11/12/2026", "WEGE3", 20, 45.8)] * 2 + [trade("14/12/2026", "WEGE3", 5, 46)]
    first = plan_import([moved(*rows)], [], ASSETS)
    assert (len(first.new), first.existing) == (3, 0)
    again = plan_import([moved(*rows)], saved(first), ASSETS)
    assert (len(again.new), again.existing, again.is_empty) == (0, 3, True)


def test_overlapping_files_of_one_upload_count_once():
    repeated = trade("11/12/2026", "WEGE3", 20, 45.8)
    plan = plan_import(
        [moved(repeated), moved(repeated, trade("14/12/2026", "WEGE3", 5, 46))], [], ASSETS
    )
    assert len(plan.new) == 2
    assert plan.periods == [
        (date(2026, 12, 11), date(2026, 12, 11)),
        (date(2026, 12, 11), date(2026, 12, 14)),
    ]


def test_trade_typed_before_is_not_repeated():
    # Liquidação em 11/12 (sexta): o negócio foi em 09/12.
    file = moved(trade("11/12/2026", "WEGE3", 20, 45.8), trade("11/12/2026", "WEGE3", 20, 45.8))
    for day in (9, 10, 11):
        plan = plan_import([file], [typed("20", day)], ASSETS)
        assert (len(plan.new), plan.existing) == (1, 1), day
        assert plan.matches[0][0] == f"typed-20-{day}"
    for other in (typed("20", 8), typed("21", 9), typed("20", 9, kind="sell")):
        assert len(plan_import([file], [other], ASSETS).new) == 2

    # Depois de marcado, o lançamento pode ser corrigido e o arquivo continua reconhecido.
    first = plan_import([file], [typed("20", 9)], ASSETS)
    confirmed = replace(typed("20", 9), matched_fingerprint=first.matches[0][1], quantity=D(19))
    again = plan_import([file], [confirmed, *saved(first)], ASSETS)
    assert (len(again.new), again.existing) == (0, 2)


def test_orders_of_one_day_match_the_row_that_sums_them():
    plan = plan_import(
        [moved(trade("11/12/2026", "WEGE3", 150, 45.8))],
        [typed("100", 9), typed("50", 9)],
        ASSETS,
    )
    assert (plan.new, plan.existing, len(plan.matches)) == ([], 1, 2)


def test_unknown_symbol_waits_for_the_person():
    file = moved(trade("11/12/2026", "ELET3", 40, 30.0), trade("11/12/2026", "WEGE3", 1, 45.0))
    plan = plan_import([file], [], ASSETS)
    unknown = plan.unknown[0]
    assert (len(plan.new), len(plan.pending)) == (1, 1)
    assert (unknown.source_symbol, unknown.quantity, unknown.suggested_symbol) == (
        "ELET3",
        D(40),
        "AXIA3",
    )
    # Resposta na hora, e a mesma resposta lembrada na importação seguinte.
    answered = plan_import([file], [], ASSETS, {"ELET3": 3})
    assert [t.asset_id for t in answered.new] == [3, 1]
    later = plan_import([moved(trade("14/12/2026", "ELET3", 5, 30.0))], saved(answered), ASSETS)
    assert later.new[0].asset_id == 3


def test_changing_the_asset_of_one_entry_does_not_change_the_next_imports():
    first = plan_import([moved(trade("11/12/2026", "WEGE3", 5, 45.0))], [], ASSETS)
    changed = [replace(t, asset_id=2) for t in saved(first)]
    plan = plan_import([moved(trade("14/12/2026", "WEGE3", 9, 45.0))], changed, ASSETS)
    assert plan.new[0].asset_id == 1


def test_position_opens_what_has_no_history_and_shows_the_difference_in_the_rest():
    files = [moved(trade("11/12/2026", "ITUB4", 180, 30.0)), held(ITUB4=200, WEGE3=10)]
    plan = plan_import(files, [], ASSETS)
    transactions = saved(plan)
    quantities = {asset: p.quantity for asset, p in positions_at(transactions).items()}
    assert quantities == {2: D(180), 1: D(10)}
    reported = {plan.assets[symbol]: units for symbol, units in plan.holdings.items()}
    (difference,) = find_differences(transactions, reported, plan.holdings_date)
    assert (difference.asset_id, difference.computed_quantity, difference.reported_quantity) == (
        2,
        D(180),
        D(200),
    )
    # A mesma Posição outra vez não abre nada de novo.
    assert plan_import(files, transactions, ASSETS).new == []


def test_history_imported_later_takes_over_the_opening_position():
    opened = saved(plan_import([held(WEGE3=30)], [], ASSETS))
    assert positions_at(opened)[1].quantity == 30
    history = plan_import([moved(trade("11/12/2026", "WEGE3", 30, 45.0))], opened, ASSETS)
    combined = positions_at([*opened, *saved(history)])[1]
    assert (combined.quantity, combined.average_price) == (D(30), D(45))


def test_trades_not_settled_yet_and_fractions_are_not_differences():
    transactions = [
        typed("100", 1),
        typed("50", 29),  # liquida em 04/01
        replace(entry("bonus", 1, "2.5"), trade_date=date(2026, 12, 15)),
    ]
    assert find_differences(transactions, {1: D(102)}, TODAY) == []
    assert len(find_differences(transactions, {}, TODAY)) == 1


def test_row_that_looks_like_an_order_told_later_is_pointed_out():
    """O arquivo traz a liquidação de 07/01, do pregão de 05/01; a ordem ficou com 20/01."""
    file = moved(trade("07/01/2026", "WEGE3", 100, 40.0))

    def pointed(**changes):
        values = {"id": "order", "source": TransactionSource.ORDER} | changes
        typed = replace(entry("buy", 20, "100", "40"), **values)
        plan = plan_import([file], [typed], ASSETS)
        assert (len(plan.new), plan.matches) == (1, [])  # avisa, mas não decide
        return list(plan.lookalikes.values())

    assert pointed() == [date(2026, 1, 20)]
    assert pointed(quantity=D(90)) == []
    assert pointed(trade_date=date(2026, 1, 2)) == []  # antes do pregão da linha
    assert pointed(source=TransactionSource.MANUAL) == []
