"""Orders against a real Postgres: isolation, transitions, idempotency and execution."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D

import pytest
from postgrest.exceptions import APIError

from app.ingestion.simulated_orders import settle_simulations
from app.market_data.calendar import first_session_after, opening
from app.market_data.models import Market, Split
from app.orders.models import ExecutorName, OrderDraft, OrderType, Side
from app.orders.simulation import cash_balance
from app.portfolio.ledger import positions_at
from app.repositories.assets_repository import AssetsRepository
from app.repositories.corporate_events_repository import CorporateEventsRepository
from app.repositories.daily_bars_repository import DailyBarsRepository
from app.repositories.ingestion_runs_repository import IngestionRunsRepository
from app.repositories.orders_repository import OrdersRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.repositories.simulations_repository import SimulationsRepository
from app.services.payouts_service import PayoutsService

BRASILIA = timezone(timedelta(hours=-3))
TODAY = datetime.now(BRASILIA).date()
TABLES = ("orders", "order_events", "simulated_accounts", "trading_limits")


@pytest.fixture(scope="module")
def assets(database):
    database.sql(
        "insert into assets (market, symbol, name, asset_class, is_active) values "
        "('b3', 'ABEV3', 'Ambev', 'stock', false), ('b3', 'EGIE3', 'Engie', 'stock', false);"
        "insert into klines_1d (symbol, open_time) values ('ETHUSDT', '2026-12-01')"
    )
    rows = AssetsRepository(database.client("service_role")).find_by_symbols(
        Market.B3, ["ABEV3", "EGIE3"]
    )
    return {row["symbol"]: row["id"] for row in rows}


def draft(symbol="ABEV3", side=Side.BUY, quantity="100", limit=None, market=Market.B3, days=15):
    return OrderDraft(
        market=market,
        asset={"symbol": symbol},
        side=side,
        order_type=OrderType.LIMIT if limit else OrderType.MARKET,
        quantity=D(quantity),
        limit_price=limit and D(limit),
        valid_until=TODAY + timedelta(days=days),
    )


class Person:
    def __init__(self, database):
        self._database = database
        self.sub, self.client = database.new_person()
        self.orders = OrdersRepository(self.client)
        self.portfolios = PortfolioRepository(self.client)
        self.real = self.portfolios.get_or_create("Minha carteira", "real")["id"]
        self.orders.configure_account(Market.B3, D(10_000), D("0.03"))
        self.simulated = self.orders.accounts()[Market.B3]["portfolio_id"]

    def simulate(self, key=None, **values):
        return self.orders.place(
            key or str(uuid.uuid4()), ExecutorName.SIMULATED, draft(**values), D(10), D("0.30")
        )

    def prepare(self, portfolio=None, **values):
        return self.orders.place(
            str(uuid.uuid4()),
            ExecutorName.PREPARED,
            draft(**values),
            D(10),
            D("0.30"),
            portfolio or self.real,
        )

    def state(self, order_id):
        return self.orders.find(order_id)["state"]

    def history(self, order_id):
        return [event["event"] for event in self.orders.events(order_id)]

    def backdate(self, order_id, confirmed_at, **columns):
        """Pretend the order was confirmed earlier; only the owner of the database can."""
        changes = {"confirmed_at": confirmed_at.isoformat()} | columns
        assignments = ", ".join(f"{name} = '{value}'" for name, value in changes.items())
        self._database.sql(f"update orders set {assignments} where id = '{order_id}'")


@pytest.fixture
def ana(database, assets):
    return Person(database)


@pytest.fixture
def bruno(database, assets):
    return Person(database)


@pytest.fixture
def job(database):
    return SimulationsRepository(database.client("service_role"))


def refused(action, *expected):
    """The database refuses, with this code or message."""
    with pytest.raises(APIError) as error:
        action()
    assert {error.value.code, error.value.message} & set(expected), error.value


def test_same_key_makes_one_order_even_at_the_same_time(ana):
    key = str(uuid.uuid4())
    people = [OrdersRepository(ana.client) for _ in range(6)]

    def send(repo):
        return repo.place(key, ExecutorName.SIMULATED, draft(), D(10), D("0.30"))

    with ThreadPoolExecutor(6) as pool:
        assert len(set(pool.map(send, people))) == 1
    (placed,) = ana.orders.list_orders()
    assert ana.history(placed["id"]) == ["confirmed", "pending"]
    refused(lambda: ana.simulate(key, quantity="200"), "idempotency_mismatch")
    refused(lambda: ana.simulate(key, side=Side.SELL), "idempotency_mismatch")


def test_a_key_belongs_to_one_person(ana, bruno):
    key = str(uuid.uuid4())
    assert ana.simulate(key) != bruno.simulate(key)


def test_nobody_reaches_the_order_of_someone_else(ana, bruno):
    order, prepared = ana.simulate(), ana.prepare()
    assert bruno.orders.find(order) is None
    assert bruno.orders.events(order) == []
    for table in TABLES:
        rows = bruno.client.table(table).select("user_id").execute().data
        assert {row["user_id"] for row in rows} <= {bruno.sub}, table
    refused(lambda: bruno.orders.cancel(order), "order_not_found")
    refused(lambda: bruno.orders.mark_not_executed(prepared), "order_not_found")
    execute = bruno.orders.mark_executed
    refused(lambda: execute(prepared, bruno.real, D(1), D(1), D(0), TODAY), "order_not_found")
    refused(lambda: bruno.prepare(portfolio=ana.real), "portfolio_not_found")
    assert (ana.state(order), ana.state(prepared)) == ("pending", "handed_off")


def test_the_tables_are_read_only_for_the_person_and_closed_to_everyone_else(database, ana):
    order = ana.simulate()
    changes = {
        "orders": {"state": "filled"},
        "order_events": {"event": "filled"},
        "simulated_accounts": {"initial_balance": 1_000_000},
        "trading_limits": {"real_orders_enabled": True},
    }
    for table, values in changes.items():
        query = ana.client.table(table)
        refused(lambda: query.insert(values).execute(), "42501")
        refused(lambda: query.update(values).eq("user_id", ana.sub).execute(), "42501")
        refused(lambda: query.delete().eq("user_id", ana.sub).execute(), "42501")
        for role in ("anon", "service_role"):
            refused(lambda: database.client(role).table(table).select("*").execute(), "42501")
    assert ana.state(order) == "pending"


def test_each_function_has_one_caller(database, ana):
    order = ana.simulate()
    settle = {"p_order_id": order, "p_state": "filled", "p_price": 0.01}
    event = {
        "p_portfolio_id": ana.simulated,
        "p_asset_id": 1,
        "p_kind": "dividend",
        "p_date": str(TODAY),
        "p_quantity": 1,
        "p_price": 1,
        "p_amount": 1_000_000,
        "p_fingerprint": "a" * 64,
    }
    for function, arguments in (
        ("settle_simulated_order", settle),
        ("record_simulated_event", event),
        ("simulated_books", {"p_market": "b3"}),
    ):
        refused(lambda: ana.client.rpc(function, arguments).execute(), "42501")
    for role in ("anon", "service_role"):
        refused(lambda: OrdersRepository(database.client(role)).cancel(order), "42501")


def test_simulated_money_cannot_be_written_by_hand(ana, assets):
    trade = {"asset_id": assets["ABEV3"], "kind": "buy", "trade_date": str(TODAY)}
    trade |= {"quantity": 1000, "price": 0.01, "portfolio_id": ana.simulated}
    entries = ana.client.table("portfolio_transactions")
    refused(lambda: entries.insert(trade).execute(), "42501")
    refused(
        lambda: ana.client.table("portfolios").insert({"name": "x", "kind": "simulated"}).execute(),
        "42501",
    )
    # Mudar o saldo só antes da primeira ordem; o custo, a qualquer momento.
    ana.orders.configure_account(Market.B3, D(5_000), None)
    ana.simulate()
    refused(lambda: ana.orders.configure_account(Market.B3, D(9_000), None), "simulation_started")
    ana.orders.configure_account(Market.B3, D(5_000), D("0.5"))
    account = ana.orders.accounts()[Market.B3]
    assert (account["initial_balance"], account["cost_pct"]) == (5_000, D("0.5"))


def test_what_the_database_does_not_accept(ana):
    for wrong, reason in (
        ({"symbol": "NADA3"}, "asset_not_found"),
        ({"quantity": "0.5"}, "whole_units"),
        ({"quantity": "-1"}, "23514"),
        ({"days": -1}, "order_validity"),
        ({"days": 91}, "order_validity"),
        ({"market": Market.CRYPTO, "symbol": "ETHUSDT"}, "simulation_missing"),
    ):
        refused(lambda: ana.simulate(**wrong), reason)
    refused(lambda: ana.prepare(market=Market.CRYPTO, symbol="ETHUSDT"), "crypto_only_simulated")
    for real in ("binance", "local_connector"):
        refused(lambda: ana.orders.place(str(uuid.uuid4()), real, draft(), D(10), D(0)), "23514")
    assert ana.orders.list_orders() == []


def test_open_orders_have_a_limit(ana):
    for _ in range(50):
        ana.simulate()
    refused(ana.simulate, "order_limit")


# Cancelamento


def test_cancel_before_any_open(ana):
    order = ana.prepare()
    ana.orders.cancel(order)
    ana.orders.cancel(order)
    assert ana.history(order) == ["confirmed", "handed_off", "cancelled"]
    refused(
        lambda: ana.orders.mark_executed(order, ana.real, D(1), D(1), D(0), TODAY), "order_state"
    )


def test_cancel_after_a_possible_open_waits_for_the_job(ana):
    order = ana.simulate()
    ana.backdate(order, datetime.now(timezone.utc) - timedelta(days=7))
    ana.orders.cancel(order)
    assert ana.state(order) == "pending"
    assert ana.history(order)[-1] == "cancel_requested"


@pytest.mark.parametrize(
    ("market", "since", "until", "opened"),
    [
        ("b3", "2026-12-29 12:59", "2026-12-29 13:00", True),
        ("b3", "2026-12-29 13:00", "2026-12-30 12:59", False),
        ("b3", "2027-01-02 01:00", "2027-01-04 12:00", False),  # sábado e domingo
        ("b3", "2026-12-25 01:00", "2026-12-25 20:00", True),  # feriado: na dúvida, sim
        ("crypto", "2026-12-26 00:00", "2026-12-26 23:59", False),
        ("crypto", "2026-12-26 23:59", "2026-12-27 00:00", True),
    ],
)
def test_when_a_session_may_have_opened(database, market, since, until, opened):
    answer = database.sql(f"select session_may_have_opened('{market}', '{since}+00', '{until}+00')")
    assert answer == ("t" if opened else "f")


# Ordem preparada


def test_prepared_order_changes_the_real_portfolio_only_when_the_person_says_so(ana, assets):
    order = ana.prepare(limit="10")
    assert ana.portfolios.transactions(ana.real) == []
    for _ in range(2):  # a repetição do mesmo envio não lança de novo
        ana.orders.mark_executed(order, ana.real, D(100), D("9.90"), D("0.30"), TODAY)
    (entry,) = ana.portfolios.transactions(ana.real)
    assert (entry.source, entry.kind, entry.price) == ("order", "buy", D("9.90"))
    assert ana.state(order) == "filled"
    again = ana.orders.mark_executed
    refused(lambda: again(order, ana.real, D(100), D(8), D(0), TODAY), "order_state")
    refused(lambda: ana.orders.cancel(order), "order_state")
    assert ana.portfolios.transactions(ana.simulated) == []


def test_executed_in_part_and_wrong_dates(ana):
    order = ana.prepare()
    send = ana.orders.mark_executed
    for day in (TODAY + timedelta(days=1), TODAY - timedelta(days=1)):
        refused(lambda: send(order, ana.real, D(30), D(10), D(0), day), "execution_date")
    refused(
        lambda: send(order, ana.simulated, D(30), D(10), D(0), TODAY + timedelta(days=9)),
        "execution_date",
    )
    send(order, ana.real, D(30), D(10), D(0), TODAY)
    found = ana.orders.find(order)
    assert (found["state"], found["executed_quantity"]) == ("partially_filled", 30)


def test_expired_order_is_asked_once_and_still_accepts_the_execution(ana):
    order = ana.prepare()
    past = datetime.now(timezone.utc) - timedelta(days=5)
    ana.backdate(order, past, valid_until=TODAY - timedelta(days=1))
    assert ana.state(order) == "expired"
    for _ in range(2):
        ana.orders.mark_not_executed(order)
    found = ana.orders.find(order)
    assert found["state"] == "expired" and found["answered_at"]
    ana.orders.mark_executed(order, ana.real, D(100), D(10), D(0), TODAY)
    assert ana.history(order) == ["confirmed", "handed_off", "expired", "not_executed", "filled"]


def test_order_prepared_before_having_a_portfolio(database, assets):
    sub, client = database.new_person()
    orders = OrdersRepository(client)
    order = orders.place(str(uuid.uuid4()), ExecutorName.PREPARED, draft(), D(10), D("0.30"))
    real = PortfolioRepository(client).get_or_create("Minha carteira", "real")["id"]
    orders.mark_executed(order, real, D(100), D(10), D(0), TODAY)
    assert orders.find(order)["portfolio_id"] == real


def test_transitions_hold_even_for_the_owner_of_the_database(database, ana):
    simulated, prepared = ana.simulate(), ana.prepare()
    for order, state in ((simulated, "handed_off"), (prepared, "pending"), (simulated, "draft")):
        with pytest.raises(RuntimeError, match="order_state"):
            database.sql(f"update orders set state = '{state}' where id = '{order}'")
    database.sql(f"update orders set state = 'expired' where id = '{simulated}'")
    with pytest.raises(RuntimeError, match="order_state"):
        database.sql(f"update orders set state = 'filled' where id = '{simulated}'")


# Execução simulada


def settle(database, market=Market.B3, now=None, **sources):
    client = database.client("service_role")
    return settle_simulations(
        market,
        SimulationsRepository(client),
        AssetsRepository(client),
        lambda asset_id, _symbol, start: DailyBarsRepository(client).session_bars(asset_id, start),
        now or datetime.now(timezone.utc),
        **sources,
    )


def store_bars(database, asset_id, start, *prices):
    """One bar per session from ``start`` on."""
    day = start
    days = []
    for price in prices:
        database.sql(
            f"insert into daily_bars values ({asset_id}, '{day}', {price}, {price + 1}, "
            f"{price - 1}, {price}, {price}, 100, 'teste') on conflict (asset_id, trade_date) "
            "do update set open = excluded.open, high = excluded.high, low = excluded.low"
        )
        days.append(day)
        day = first_session_after(Market.B3, opening(Market.B3, day))
    return days


def test_execution_from_the_confirmation_to_the_balance(database, ana, assets):
    confirmed_at = datetime.now(timezone.utc) - timedelta(days=14)
    first = first_session_after(Market.B3, confirmed_at)
    known = first - timedelta(days=1)
    database.sql(
        f"insert into daily_bars values ({assets['ABEV3']}, '{known}', 1, 1, 1, 1, 1, 1, 'teste')"
        " on conflict do nothing"
    )
    days = store_bars(database, assets["ABEV3"], first, 20.0, 21.0, 22.0)
    buy, expensive = ana.simulate(), ana.simulate(quantity="400")
    sale = ana.simulate(side=Side.SELL, quantity="50", limit="23")
    for i, order in enumerate((buy, expensive, sale)):
        ana.backdate(order, confirmed_at + timedelta(seconds=i))

    assert settle(database).failed == 0
    found = ana.orders.find(buy)
    assert (found["state"], found["executed_price"], found["executed_on"]) == (
        "filled",
        20,
        str(days[0]),
    )
    assert ana.orders.find(expensive)["reject_reason"] == "insufficient_balance"
    assert ana.orders.find(sale)["executed_price"] == 23
    assert ana.history(sale) == ["confirmed", "pending", "filled"]

    entries = ana.portfolios.transactions(ana.simulated)
    assert positions_at(entries)[assets["ABEV3"]].quantity == 50
    # 10.000 − 2.000 − 0,60 + 1.150 − 0,35 (0,345 arredondado)
    assert cash_balance(D(10_000), entries) == D("9149.05")
    assert ana.portfolios.transactions(ana.real) == []

    before = ana.portfolios.export()
    settle(database)
    assert ana.portfolios.export() == before  # rodar de novo não muda nada


def test_split_reaches_the_simulated_portfolio_once(database, ana, assets):
    confirmed_at = datetime.now(timezone.utc) - timedelta(days=14)
    days = store_bars(
        database, assets["EGIE3"], first_session_after(Market.B3, confirmed_at), 20.0, 21.0, 22.0
    )
    ana.backdate(ana.simulate(symbol="EGIE3"), confirmed_at)

    # Pago na mesma manhã, para quem tinha 100 na data-com, antes do desdobramento.
    database.sql(
        "insert into corporate_events (asset_id, event_type, amount, record_date, payment_date, "
        f"source) values ({assets['EGIE3']}, 'dividend', 0.5, '{days[1]}', '{TODAY}', 'teste')"
    )
    payouts = PayoutsService(CorporateEventsRepository(database.client("service_role")))
    for _ in range(2):
        settle(database, splits={assets["EGIE3"]: [Split(days[2], D(2))]}, payouts_source=payouts)
    entries = ana.portfolios.transactions(ana.simulated)
    assert [(e.kind, e.quantity, e.price) for e in entries] == [
        ("buy", 100, 40),
        ("split", 100, None),
        ("dividend", 100, D("0.5")),
    ]
    assert entries[-1].amount == 50


def test_splits_found_by_earlier_runs_are_read_again(database):
    runs = IngestionRunsRepository(database.client("service_role"))
    now = datetime.now(timezone.utc)
    found = {"asset_id": 1, "ex_date": "2026-12-29", "ratio": "2"}
    runs.record("b3-daily", now, now, details={"splits": [found]})
    runs.record("b3-daily", now, now, details={"rows": 1})  # rodada anterior a esta versão
    assert runs.splits_since(now - timedelta(minutes=1)) == [found]


def test_the_database_refuses_a_price_known_before_the_confirmation(ana, job):
    order = ana.simulate(limit="10")

    def fill(executed_at, price="10"):
        arguments = {
            "p_order_id": order,
            "p_state": "filled",
            "p_executed_at": executed_at.isoformat(),
            "p_date": str(TODAY),
            "p_price": price,
            "p_costs": "0",
        }
        return job.supabase.rpc("settle_simulated_order", arguments).execute().data

    now = datetime.now(timezone.utc)
    refused(lambda: fill(now - timedelta(minutes=1)), "P0001")
    refused(lambda: fill(now + timedelta(days=1)), "P0001")
    ana.backdate(order, now - timedelta(hours=1))
    refused(lambda: fill(now - timedelta(minutes=1), "10.01"), "P0001")
    assert fill(now - timedelta(minutes=1)) is True
    assert fill(now - timedelta(minutes=1)) is False
    assert len(ana.portfolios.transactions(ana.simulated)) == 1


def test_the_job_never_learns_whose_portfolio_it_is(ana, job, assets):
    ana.simulate()
    ana.portfolios.add_transaction(ana.real, _buy(assets["ABEV3"]))
    rows = job.supabase.rpc("simulated_books", {"p_market": "b3"}).execute()
    assert ana.sub not in rows.model_dump_json() and ana.real not in rows.model_dump_json()
    job._PAGE_SIZE = 1
    ids = [book.portfolio_id for book in job.books(Market.B3)]
    assert ana.simulated in ids and len(ids) == len(set(ids))
    event = {"p_asset_id": assets["ABEV3"], "p_date": str(TODAY), "p_quantity": 1, "p_price": 1}
    event |= {"p_amount": 1, "p_fingerprint": "b" * 64}
    for portfolio, kind in ((ana.real, "dividend"), (ana.simulated, "buy")):
        refused(
            lambda: job.supabase.rpc(
                "record_simulated_event", event | {"p_portfolio_id": portfolio, "p_kind": kind}
            ).execute(),
            "P0001",
        )


def _buy(asset_id):
    from app.portfolio.models import Transaction, TransactionKind

    return Transaction(
        asset_id=asset_id, kind=TransactionKind.BUY, trade_date=TODAY, quantity=D(1), price=D(1)
    )


def test_crypto_has_its_own_money_and_registers_the_asset(database, ana):
    ana.orders.configure_account(Market.CRYPTO, D(2_000), D("0.1"))
    order = ana.simulate(market=Market.CRYPTO, symbol="ETHUSDT", quantity="0.25")
    accounts = ana.orders.accounts()
    assert ana.orders.find(order)["portfolio_id"] == accounts[Market.CRYPTO]["portfolio_id"]
    now = datetime.now(timezone.utc)
    ana.backdate(order, now - timedelta(days=1))
    rows = [{"trade_date": now.date(), "open": 2964.18, "high": 2965, "low": 2960}]
    client = database.client("service_role")
    settle_simulations(
        Market.CRYPTO,
        SimulationsRepository(client),
        AssetsRepository(client),
        lambda *_: rows,
        now,
    )
    found = ana.orders.find(order)
    assert (found["executed_price"], found["executed_costs"]) == (D("2964.18"), D("0.74"))


def test_asset_with_an_open_order_starts_to_receive_prices(database, ana, assets):
    database.sql("update assets set is_active = false where symbol = 'EGIE3'")
    ana.prepare(symbol="EGIE3")
    AssetsRepository(database.client("service_role")).activate_held()
    assert AssetsRepository(ana.client).find(Market.B3, "EGIE3")["is_active"]


def test_portfolio_with_orders_stays_and_the_account_takes_everything(database, ana, bruno):
    order = ana.prepare()
    ana.simulate()
    ana.orders.mark_executed(order, ana.real, D(100), D(10), D(0), TODAY)
    for portfolio in (ana.real, ana.simulated):
        delete = ana.client.table("portfolios").delete().eq("id", portfolio)
        refused(lambda: delete.execute(), "23503")
    kept = bruno.simulate()
    exported = ana.orders.export()
    assert len(exported["orders"]) == 2 and len(exported["order_events"]) == 5

    ana.portfolios.delete_account()
    left = " union all ".join(
        f"select count(*) from {table} where user_id = '{ana.sub}'"
        for table in (*TABLES, "portfolios", "portfolio_transactions")
    )
    assert set(database.sql(left).split()) == {"0"}
    assert bruno.state(kept) == "pending"


def test_known_date_is_the_one_of_the_market(database):
    assert database.sql("select market_today('b3')") == str(datetime.now(BRASILIA).date())
    assert date.fromisoformat(database.sql("select market_today('crypto')"))


def test_execution_replaces_the_row_that_the_import_had_brought(ana, bruno, assets):
    """Importou o arquivo e só depois disse "já executei": um negócio, um lançamento."""
    fingerprint = "a" * 64
    for person in (ana, bruno):
        person.client.table("portfolio_transactions").insert(
            {
                "portfolio_id": person.real,
                "asset_id": assets["ABEV3"],
                "source_symbol": "ABEV3",
                "kind": "buy",
                "trade_date": TODAY.isoformat(),
                "quantity": 100,
                "price": 10,
                "source": "b3_movements",
                "fingerprint": fingerprint,
            }
        ).execute()
    (imported,) = ana.portfolios.transactions(ana.real)
    (of_bruno,) = bruno.portfolios.transactions(bruno.real)
    order, other = ana.prepare(), ana.prepare()
    ana.orders.mark_executed(
        order, ana.real, D(100), D("9.90"), D("0.30"), TODAY, imported_id=imported.id
    )
    (entry,) = ana.portfolios.transactions(ana.real)
    assert (entry.source, entry.quantity, entry.price) == ("order", 100, D("9.90"))
    assert entry.matched_fingerprint == fingerprint  # o mesmo arquivo não o traz de volta

    # O lançamento de outra pessoa não sai.
    ana.orders.mark_executed(
        other, ana.real, D(100), D("9.90"), D("0.30"), TODAY, imported_id=of_bruno.id
    )
    assert bruno.portfolios.transactions(bruno.real) == [of_bruno]


@pytest.mark.parametrize("field", ["p_limit_price", "p_reference_price"])
def test_order_refuses_a_price_that_is_not_a_number(ana, field):
    """O PostgREST é público, e "NaN" passa por "> 0": faria o job da B3 falhar todo dia."""
    arguments = {
        "p_idempotency_key": str(uuid.uuid4()),
        "p_executor": "simulated",
        "p_market": "b3",
        "p_symbol": "ABEV3",
        "p_side": "buy",
        "p_order_type": "limit",
        "p_quantity": "1",
        "p_limit_price": "10",
        "p_valid_until": TODAY.isoformat(),
        "p_reference_price": "10",
        "p_estimated_costs": "0",
    }
    send = ana.client.rpc("place_order", arguments | {field: "NaN"})
    refused(lambda: send.execute(), "23514")


def test_one_person_cannot_make_the_job_follow_every_listed_asset(database, ana, bruno, assets):
    database.sql(
        "insert into assets (market, symbol, name, asset_class, is_active) "
        "select 'b3', 'Z' || n, 'Teste', 'stock', false from generate_series(1, 450) n;"
        "insert into portfolio_transactions "
        "(user_id, portfolio_id, asset_id, kind, trade_date, quantity, price) "
        f"select '{ana.sub}', '{ana.real}', id, 'buy', '2026-01-05', 1, 1 "
        "from assets where name = 'Teste';"
        "insert into portfolio_transactions "
        "(user_id, portfolio_id, asset_id, kind, trade_date, quantity, price) "
        f"select '{bruno.sub}', '{bruno.real}', id, 'buy', '2026-01-05', 1, 1 "
        "from assets where symbol = 'Z450';"
    )
    job = AssetsRepository(database.client("service_role"))
    try:
        for _ in range(2):  # a rodada seguinte não continua de onde a outra parou
            job.activate_held()
        followed = "select count(*) from assets where market = 'b3' and is_active"
        assert database.sql(f"{followed} and not forecast_enabled") == "400"
        assert database.sql(f"{followed} and symbol = 'Z450'") == "1"  # o de mais pessoas
    finally:
        database.sql(
            "delete from portfolio_transactions where asset_id in "
            "(select id from assets where name = 'Teste');"
            "delete from assets where name = 'Teste'"
        )
