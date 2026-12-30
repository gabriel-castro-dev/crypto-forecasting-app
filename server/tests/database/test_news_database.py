"""The news repository against a real Postgres and PostgREST."""

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from postgrest.exceptions import APIError

from app.market_data.models import Market
from app.news.models import AssetKey, FilingType, LinkedItem, NewsItem, NewsKind
from app.repositories.corporate_events_repository import CorporateEventsRepository
from app.repositories.errors import is_missing_column
from app.repositories.news_repository import NewsRepository, SourceState
from app.services.news_service import read_cursor, write_cursor

_MIGRATIONS = Path(__file__).resolve().parents[3] / "supabase" / "migrations"
_NOON = datetime(2026, 12, 29, 12, tzinfo=timezone.utc)
_PETR, _VALE = AssetKey(Market.B3, "PETR4"), AssetKey(Market.B3, "VALE3")
_BTC = AssetKey(Market.CRYPTO, "BTCUSDT")


def _linked(number, *assets, minutes=0, title="Manchete", topic=None, label=None, **changes):
    values = {"source": "valor", "kind": NewsKind.NEWS} | changes
    item = NewsItem(
        title=title,
        url=f"https://x.test/{number}",
        published_at=_NOON + timedelta(minutes=minutes),
        **values,
    )
    market = assets[0].market if assets else Market.B3
    return LinkedItem(item, market, dict.fromkeys(assets, "name"), topic, label)


@pytest.fixture
def jobs(database):
    database.sql("delete from public.news_items; delete from public.news_sources")
    return NewsRepository(supabase=database.client("service_role"))


@pytest.fixture
def person(database):
    return NewsRepository(supabase=database.new_person()[1])


def _titles(rows):
    return [row["title"] for row in rows]


def test_saving_twice_keeps_one_row_with_the_newest_title(jobs, person):
    assert jobs.save([_linked(1, _PETR, title="Antes"), _linked(2, title="Mercado")]) == 2
    assert jobs.save([_linked(1, _PETR, title="Depois"), _linked(3, _PETR, minutes=1)]) == 1
    assert _titles(person.list_for_asset(_PETR, 10, None)) == ["Manchete", "Depois"]


def test_interrupted_run_is_completed_by_the_next(database, jobs, person):
    jobs.save([_linked(1, _PETR)])
    database.sql("delete from public.news_item_assets")
    assert jobs.save([_linked(1, _PETR)]) == 0
    assert len(person.list_for_asset(_PETR, 10, None)) == 1


def test_pages_do_not_lose_items_of_the_same_second(jobs, person):
    jobs.save([_linked(number, _PETR, _VALE, title=str(number)) for number in range(5)])
    read, cursor = [], None
    while page := person.list_for_asset(_PETR, 2, cursor):
        read += _titles(page)
        cursor = read_cursor(write_cursor(page[-1]))
    assert sorted(read) == ["0", "1", "2", "3", "4"]


def test_headlines_leave_out_filings_and_the_other_market(jobs, person):
    filing = {"kind": NewsKind.FILING, "filing_type": FilingType.NOTICE, "source": "b3"}
    jobs.save([_linked(1, _PETR), _linked(2, _PETR, **filing), _linked(3, _BTC, title="Bitcoin")])
    assert _titles(person.list_headlines(Market.CRYPTO, 10, None)) == ["Bitcoin"]
    assert len(person.list_headlines(Market.B3, 10, None)) == 1
    [row] = jobs.filings_since("b3", _NOON)
    assert (row["filing_type"], row["symbols"]) == ("notice", {"PETR4"})


def test_topics_labels_and_the_assets_of_each_headline(jobs, person):
    jobs.save(
        [
            _linked(1, title="Selic", topic="economy", label="rates"),
            _linked(2, title="Guerra", topic="world", label="war", minutes=1),
            _linked(3, _PETR, _VALE, title="Empresas", topic="companies", minutes=2),
            _linked(4, title="Fechou", topic="market_close", label="exchange", minutes=3),
        ]
    )
    rows = person.list_headlines(Market.B3, 10, None, ["economy", "world"])
    assert [(row["title"], row["label"]) for row in rows] == [("Guerra", "war"), ("Selic", "rates")]
    before = read_cursor(write_cursor(rows[0]))
    assert _titles(person.list_headlines(Market.B3, 10, before, ["economy", "world"])) == ["Selic"]
    [companies] = person.list_headlines(Market.B3, 1, None, ["companies"])
    assert companies["symbols"] == {"PETR4", "VALE3"}
    assert _titles(person.list_for_symbols(Market.B3, ["VALE3", "WEGE3"], 5, None)) == ["Empresas"]
    end = _NOON + timedelta(minutes=5)
    assert _titles(person.closing_headlines(_NOON, end, 5)) == ["Fechou"]
    assert person.closing_headlines(_NOON, _NOON + timedelta(minutes=3), 5) == []


def test_everything_works_without_topic_before_its_migration(database, jobs, person):
    migration = next(_MIGRATIONS.glob("*_news_topics.sql")).read_text("utf-8")
    database.sql("alter table public.news_items drop column topic cascade, drop column label")
    _reload_schema(database)
    try:
        linked = _linked(1, _PETR, title="Antes", topic="economy", label="rates")
        assert jobs.save([linked]) == 1
        assert _titles(person.list_headlines(Market.B3, 5, None)) == ["Antes"]
        assert len(person.list_for_asset(_PETR, 5, None)) == 1
        assert len(person.recent_headlines(Market.B3, _NOON, 5)) == 1
        with pytest.raises(APIError) as refused:
            person.list_headlines(Market.B3, 5, None, ["economy"])
        assert is_missing_column(refused.value)
    finally:
        database.sql(migration)
        _reload_schema(database)
    # A coleta seguinte dá o assunto ao que já estava gravado, sem repetir a linha.
    assert jobs.save([linked]) == 0
    assert _titles(person.list_headlines(Market.B3, 5, None, ["economy"])) == ["Antes"]


def _reload_schema(database):
    database.sql("notify pgrst, 'reload schema'")
    time.sleep(2)


def test_texts_between_two_instants_with_the_assets_asked_for(jobs, person):
    jobs.save([_linked(number, _PETR, _VALE, minutes=number) for number in range(4)])
    start, end = _NOON, _NOON + timedelta(minutes=2)
    rows = person.published_between(Market.B3, ["PETR4", "WEGE3"], start, end)
    assert [(row["url"][-1], row["symbols"]) for row in rows] == [
        ("1", {"PETR4"}),
        ("2", {"PETR4"}),
    ]


def test_retention_removes_the_links_too(database, jobs):
    jobs.save([_linked(1, _PETR), _linked(2, _PETR, minutes=5)])
    jobs.delete_before(_NOON + timedelta(minutes=1))
    assert database.sql("select count(*) from public.news_item_assets") == "1"


def test_state_of_the_sources(jobs, person):
    jobs.save_source("valor", SourceState(None, 1))
    jobs.save_source("valor", SourceState(_NOON, 0))
    assert person.source_states() == {"valor": SourceState(_NOON, 0)}


def test_people_only_read_and_visitors_see_nothing(database, jobs, person):
    jobs.save([_linked(1, _PETR)])
    for write in (
        lambda: person.save([_linked(2, _PETR)]),
        lambda: person.save_source("valor", SourceState()),
        lambda: person.delete_before(_NOON + timedelta(days=1)),
    ):
        with pytest.raises(APIError) as refused:
            write()
        assert refused.value.code == "42501"
    visitor = NewsRepository(supabase=database.client("anon"))
    with pytest.raises(APIError):
        visitor.list_for_asset(_PETR, 10, None)


@pytest.mark.parametrize(
    "columns",
    [
        "('valor', 'news', null, 'b3', 't', 'http://x.test/a', now())",
        "('valor', 'news', null, 'b3', '', 'https://x.test/a', now())",
        "('valor', 'news', 'notice', 'b3', 't', 'https://x.test/a', now())",
        "('b3', 'filing', null, 'b3', 't', 'https://x.test/a', now())",
    ],
)
def test_database_refuses_invalid_rows(database, columns):
    with pytest.raises(RuntimeError, match="check constraint"):
        database.sql(
            "insert into public.news_items "
            f"(source, kind, filing_type, market, title, url, published_at) values {columns}"
        )


@pytest.mark.parametrize(
    "columns",
    [
        "('valor', 'news', null, 'sports', null)",
        "('valor', 'news', null, 'economy', 'Juros!')",
        "('valor', 'news', null, null, 'rates')",
        "('b3', 'filing', 'notice', 'economy', null)",
    ],
)
def test_database_refuses_invalid_topics(database, columns):
    with pytest.raises(RuntimeError, match="check constraint"):
        database.sql(
            "insert into public.news_items (source, kind, filing_type, topic, label, market, title,"
            f" url, published_at) select v.*, 'b3', 't', 'https://x.test/a', now() from (values {columns})"
            " as v"
        )


def test_payouts_still_to_be_paid(database, person):
    today = _NOON.date()
    database.sql(
        "insert into public.assets (market, symbol, name, asset_class, is_active) values "
        "('b3', 'PROV3', 'Provento', 'stock', true), ('b3', 'SAIU3', 'Fora', 'stock', false);"
        "insert into public.corporate_events "
        "(asset_id, event_type, amount, record_date, payment_date, source) "
        "select id, 'dividend', v.amount, v.record_date::date, v.payment_date::date, 'b3' "
        "from public.assets, (values (1, '2026-12-01', '2027-01-15'), (2, '2026-12-01', null), "
        "(3, '2024-12-01', null), (4, '2026-11-01', '2026-12-29')) "
        "as v (amount, record_date, payment_date) where symbol in ('PROV3', 'SAIU3')"
    )
    events = CorporateEventsRepository(supabase=person.supabase)
    rows = events.list_upcoming(Market.B3, today, today - timedelta(days=365))
    assert [(float(row["amount"]), row["asset"]["symbol"]) for row in rows] == [
        (1.0, "PROV3"),
        (2.0, "PROV3"),
    ]
