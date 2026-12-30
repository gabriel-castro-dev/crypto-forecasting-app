"""The collection job, with in-memory sources and repository."""

import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest
from postgrest.exceptions import APIError

from app.market_data.models import Market, MarketDataError
from app.news.collect import collect_news
from app.news.matching import AssetMatcher
from app.news.models import AssetKey, FilingType, NewsItem, NewsKind
from app.news.rescue import HeadlineRescue
from app.news.sources import company_names, topic_rules
from app.repositories.news_repository import SourceState

_NOW = datetime(2026, 12, 30, 0, 40, tzinfo=timezone.utc)
_PETR = AssetKey(Market.B3, "PETR4")


def _news(title, source="valor", hours=5, url=None):
    return NewsItem(
        source,
        NewsKind.NEWS,
        title,
        url or f"https://x.test/{title}",
        _NOW - timedelta(hours=hours),
    )


def _filing(source, number, published, filing_type=FilingType.MATERIAL_FACT):
    return NewsItem(
        source,
        NewsKind.FILING,
        "Fato relevante",
        f"https://{source}.test/{number}",
        published,
        filing_type=filing_type,
        time_known=source != "cvm",
        issuer_root="PETR",
    )


class FakeSource:
    def __init__(self, source, answer):
        self.source, self.answer, self.since = source, answer, None

    def fetch(self, since):
        self.since = since
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


class FakeRepo:
    def __init__(self, states=None):
        self.states = states or {}
        self.items = {}
        self.cutoff = None

    def source_states(self):
        return dict(self.states)

    def save_source(self, source, state):
        self.states[source] = state

    def save(self, linked):
        new = {each.item.url: each for each in linked if each.item.url not in self.items}
        self.items |= new
        return len(new)

    def filings_since(self, source, start):
        return [
            {
                "published_at": each.item.published_at.isoformat(),
                "filing_type": each.item.filing_type,
                "symbols": {key.symbol for key in each.assets},
            }
            for each in self.items.values()
            if each.item.source == source and each.item.published_at >= start
        ]

    def delete_before(self, cutoff):
        self.cutoff = cutoff


def _collect(repo, *sources, rescue=None):
    matcher = AssetMatcher([(_PETR, None)], company_names(), topic_rules())
    return collect_news(sources, matcher, repo, _NOW, rescue)


def _titles(repo):
    return [each.item.title for each in repo.items.values()]


def test_only_followed_assets_and_the_market_are_kept():
    repo = FakeRepo()
    answer = [_news("Petrobras corta preço"), _news("Dólar sobe"), _news("Goleiro desaparece")]
    report = _collect(repo, FakeSource("valor", answer))
    assert _titles(repo) == ["Petrobras corta preço", "Dólar sobe"]
    assert (report.read, report.kept, report.added) == ({"valor": 3}, {"valor": 2}, 2)
    assert repo.items["https://x.test/Petrobras corta preço"].assets == {_PETR: "name"}


def test_running_again_adds_nothing():
    repo = FakeRepo()
    source = FakeSource("valor", [_news("Dólar sobe")])
    assert [_collect(repo, source).added for _ in range(2)] == [1, 0]


def test_story_republished_by_the_same_outlet_enters_once_with_the_first_link():
    repo = FakeRepo()
    answer = [
        _news("Dólar sobe", hours=1, url="https://x.test/2"),
        _news("Dólar sobe", hours=3, url="https://x.test/1"),
    ]
    _collect(repo, FakeSource("valor", answer))
    assert list(repo.items) == ["https://x.test/1"]


def test_future_date_is_refused():
    repo = FakeRepo()
    _collect(repo, FakeSource("valor", [_news("Dólar sobe", hours=-5)]))
    assert repo.items == {}


def test_failing_source_does_not_stop_the_others():
    before = _NOW - timedelta(hours=8)
    repo = FakeRepo({"valor": SourceState(before)})
    report = _collect(
        repo,
        FakeSource("valor", MarketDataError("HTTP 403")),
        FakeSource("infomoney", [_news("Dólar sobe", "infomoney")]),
    )
    assert _titles(repo) == ["Dólar sobe"]
    assert (report.failed, report.problems) == ({"valor": "MarketDataError: HTTP 403"}, [])
    assert repo.states == {
        "valor": SourceState(before, 1),
        "infomoney": SourceState(_NOW, 0),
    }


def test_third_failure_in_a_row_is_a_problem():
    repo = FakeRepo({"valor": SourceState(None, 2)})
    report = _collect(repo, FakeSource("valor", ValueError()), FakeSource("infomoney", []))
    assert report.problems == ["valor: 3 falhas seguidas"]


def test_every_source_down_is_a_problem():
    report = _collect(FakeRepo(), FakeSource("valor", ValueError()))
    assert report.problems == ["nenhuma fonte respondeu"]


@pytest.mark.parametrize(
    ("last_success", "expected"),
    [
        (None, timedelta(days=30)),
        (timedelta(hours=8), timedelta(hours=48)),
        (timedelta(days=5), timedelta(days=5, hours=1)),
        (timedelta(days=80), timedelta(days=30)),
    ],
)
def test_period_covers_what_was_missed(last_success, expected):
    state = SourceState(last_success and _NOW - last_success)
    source = FakeSource("valor", [])
    _collect(FakeRepo({"valor": state}), source)
    assert source.since == _NOW - expected


class SpyRescue(HeadlineRescue):
    def __init__(self):
        super().__init__()
        self.titles = []

    def rescue(self, items):
        self.titles += [item.title for item in items]
        return super().rescue(items)


def test_only_new_headlines_the_rules_leave_out_get_a_second_look():
    repo = FakeRepo({"valor": SourceState(_NOW - timedelta(hours=8))})
    rescue = SpyRescue()
    answer = [
        _news("Dólar sobe", hours=2),
        _news("Bitcoin sobe", hours=2),
        _news("Petrobras muda sede", hours=2),
        _news("Teto do Simples aumenta", hours=2),
        _news("Vista na rodada anterior", hours=10),
        _filing("valor", 1, _NOW - timedelta(hours=2)),
    ]
    report = _collect(repo, FakeSource("valor", answer), rescue=rescue)
    assert rescue.titles == ["Teto do Simples aumenta"]
    assert report.rescue.unchecked == 1


def test_retention_is_90_days():
    repo = FakeRepo()
    _collect(repo, FakeSource("valor", []))
    assert repo.cutoff == _NOW - timedelta(days=90)


def test_cvm_only_brings_what_the_exchange_did_not_publish():
    midnight = datetime(2026, 12, 28, 3, tzinfo=timezone.utc)
    # Entregue à noite: a B3 publica na manhã seguinte.
    exchange = _filing("b3", 1, datetime(2026, 12, 29, 11, 0, tzinfo=timezone.utc))
    answers = [
        _filing("cvm", 1, midnight),
        _filing("cvm", 2, midnight),
        _filing("cvm", 3, midnight, FilingType.NOTICE),
        _filing("cvm", 4, midnight - timedelta(days=5)),
    ]
    repo = FakeRepo()
    _collect(repo, FakeSource("b3", [exchange]), FakeSource("cvm", answers))
    kept = sorted(url for url in repo.items if "cvm" in url)
    # O documento 1 é o da B3; o 2 é um segundo fato do mesmo dia.
    assert kept == ["https://cvm.test/2", "https://cvm.test/3", "https://cvm.test/4"]


# O job


def _run_job(collected, runs):
    import jobs

    with (
        patch.object(sys, "argv", ["jobs.py", "news"]),
        patch.object(jobs, "setup_logging"),
        patch.object(jobs, "AssetsRepository"),
        patch.object(jobs, "SymbolsRepository"),
        patch.object(jobs, "NewsRepository"),
        patch.object(jobs, "IngestionRunsRepository", return_value=runs),
        patch.object(jobs, "collect_news", **collected),
        patch.object(jobs, "_headline_rescue"),
    ):
        return jobs.main()


@pytest.mark.parametrize(
    ("env", "model"),
    [
        ({"ANTHROPIC_API_KEY": "chave"}, None),
        ({"NEWS_AI_RESCUE": "true"}, None),
        ({"NEWS_AI_RESCUE": "true", "ANTHROPIC_API_KEY": ""}, None),
        ({"NEWS_AI_RESCUE": "true", "ANTHROPIC_API_KEY": "chave"}, "claude-haiku-5-5"),
    ],
)
def test_ai_only_enters_when_turned_on_and_with_a_key(env, model):
    import jobs
    from config import Settings

    with patch.dict("os.environ", {"SUPABASE_URL": "https://x.test"} | env, clear=True):
        settings = Settings(_env_file=None)
        with patch.object(jobs, "get_settings", return_value=settings):
            assert jobs._headline_rescue().report.model == model


def test_job_records_a_partial_failure_and_succeeds():
    from app.news.collect import NewsReport

    runs = MagicMock()
    report = NewsReport(added=3, read={"b3": 9}, failed={"valor": "HTTP 403"})
    assert _run_job({"return_value": report}, runs) == 0
    recorded = runs.record.call_args.kwargs
    assert (recorded["rows_written"], recorded["error"]) == (3, None)
    assert recorded["details"]["failed"] == {"valor": "HTTP 403"}

    assert _run_job({"return_value": replace(report, problems=["valor: 3"])}, runs) == 1
    assert runs.record.call_args.kwargs["error"] == "valor: 3"


def test_job_warns_and_ends_well_before_the_migration(caplog):
    runs = MagicMock()
    missing = APIError({"code": "PGRST205", "message": "news_sources"})
    assert _run_job({"side_effect": missing}, runs) == 0
    assert "20261230150000_news.sql" in caplog.text
    runs.record.assert_not_called()

    assert _run_job({"side_effect": APIError({"code": "42501", "message": "x"})}, runs) == 1
