"""The news routes, with prices and texts in memory."""

import os
from datetime import date, datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from postgrest.exceptions import APIError

from app.auth.verifier import UserClaims
from app.market_data.calendar import closed_sessions
from app.market_data.models import Market
from app.news.models import AssetKey
from app.repositories.news_repository import Cursor, SourceState
from app.services.news_service import NewsService
from config import get_settings

# Quarta-feira de manhã. O pregão de 29/12/2026 fechou às 18h de Brasília.
_NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
_LAST = date(2026, 12, 29)
_CLOSE = "2026-12-29T21:00:00+00:00"
_PORTFOLIO = "/portfolios/8f8f0000-0000-0000-0000-000000000009/news-highlights"
_PETR = {"id": 1, "market": "b3", "symbol": "PETR4"}
_WEGE = {"id": 2, "market": "b3", "symbol": "WEGE3"}


def _text(number, published_at, kind="news", filing_type=None, symbols=("PETR4",), **changes):
    return {
        "id": number,
        "source": "b3" if kind == "filing" else "valor",
        "kind": kind,
        "filing_type": filing_type,
        "title": f"Texto {number}",
        "url": f"https://x.test/{number}",
        "published_at": published_at,
        "time_known": True,
        "symbols": set(symbols),
    } | changes


class FakeNews:
    def __init__(self, rows=()):
        self.rows = sorted(rows, key=lambda row: (row["published_at"], row["id"]))
        self.states = {}
        self.asked = None

    def _newest_first(self, limit):
        return self.rows[::-1][:limit]

    def list_for_asset(self, key, limit, before):
        self.asked = (key, limit, before)
        return self._newest_first(limit)

    def list_headlines(self, market, limit, before, topics):
        self.asked = (market, limit, before, topics)
        return self._newest_first(limit)

    def list_for_symbols(self, market, symbols, limit, before):
        self.asked = (market, symbols, limit, before)
        return [row for row in self._newest_first(limit) if row["symbols"] & symbols]

    def published_between(self, market, symbols, start, end):
        return [
            row
            for row in self.rows
            if row["symbols"] & set(symbols)
            and start < datetime.fromisoformat(row["published_at"]) <= end
        ]

    def source_states(self):
        return self.states


def _closes(last_return, days):
    """Prices that swing 1% a day and then move ``last_return`` percent."""
    price, path = 100.0, []
    for number, day in enumerate(days):
        change = last_return if day == days[-1] else (1 if number % 2 else -1)
        price *= 1 + change / 100 if number else 1
        path.append((day, price, price))
    return path


class World:
    """Everything the service reads."""

    def __init__(self):
        self.news = FakeNews()
        self.sessions = [day for day in closed_sessions(_NOW) if day <= _LAST][-80:]
        self.returns = {"PETR4": -6, "WEGE3": 0.5, "ETHUSDT": -8.5, "BTCUSDT": -8}
        self.index = {day: 100.0 for day in self.sessions}
        self.held = [_PETR, _WEGE]

    def service(self):
        catalog, bars, benchmarks = MagicMock(), MagicMock(), MagicMock()
        catalog.find.side_effect = lambda market, symbol: (
            {"id": 1, "market": market, "symbol": symbol} if symbol in self.returns else None
        )
        catalog.bars.side_effect = lambda asset, limit, start: [
            {"trade_date": day.isoformat(), "close": close, "adj_close": adjusted}
            for day, close, adjusted in reversed(self._path(asset))
        ]
        bars.closes_by_asset.side_effect = lambda ids, start: {
            asset["id"]: self._path(asset) for asset in self.held if asset["id"] in ids
        }
        benchmarks.history.side_effect = lambda code, start: [
            {"date": day.isoformat(), "value": value} for day, value in self.index.items()
        ]
        return NewsService(self.news, catalog, bars, benchmarks, now=_NOW), catalog

    def _path(self, asset):
        days = self.sessions
        if asset["market"] == Market.CRYPTO:
            days = [_LAST - timedelta(days=n) for n in range(79, -1, -1)]
        return _closes(self.returns[asset["symbol"]], days)


@pytest.fixture
def world():
    return World()


@pytest.fixture(scope="module")
def app():
    environment = {
        "SUPABASE_URL": "https://test-project.supabase.co",
        "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test",
    }
    with patch.dict(os.environ, environment):
        get_settings.cache_clear()
        from app.main import create_app

        yield create_app()
    get_settings.cache_clear()


@pytest.fixture
def get(app, world):
    from app.controllers import deps

    portfolios = MagicMock()
    portfolios.held_assets.side_effect = lambda portfolio_id: world.held
    app.dependency_overrides = {
        deps.get_claims: lambda: UserClaims(sub="x", role="authenticated"),
        deps.get_asset_catalog: lambda: world.service()[1],
        deps.get_news_service: lambda: world.service()[0],
        deps.get_portfolio_service: lambda: portfolios,
    }
    client = TestClient(app)
    yield lambda path: client.get(f"/api/v1{path}")
    app.dependency_overrides = {}


def _moves(get, path="/assets/b3/PETR4/moves"):
    return get(path).json()


# Notícias do ativo


def test_page_of_an_asset(get, world):
    world.news.rows = [
        _text(1, "2026-12-28T10:00:00+00:00", "filing", "notice"),
        _text(2, "2026-12-29T10:00:00+00:00", title="<b>&"),
        _text(3, "2026-12-29T10:00:00+00:00"),
    ]
    world.news.states = {
        "valor": SourceState(datetime(2026, 12, 30, 9, tzinfo=timezone.utc)),
        "b3": SourceState(datetime(2026, 12, 30, 10, tzinfo=timezone.utc)),
        "cvm": SourceState(None, 2),
    }
    page = get("/assets/b3/petr4/news?limit=2").json()
    assert [item["id"] for item in page["items"]] == [3, 2]
    assert page["items"][1] == {
        "id": 2,
        "kind": "news",
        "filing_type": None,
        "title": "<b>&",
        "source_name": "Valor",
        "url": "https://x.test/2",
        "published_at": "2026-12-29T10:00:00Z",
        "time_known": True,
        "topic": None,
        "label": None,
        "symbols": ["PETR4"],
    }
    assert page["updated_at"] == "2026-12-30T10:00:00Z"
    assert page["sources"] == [
        "B3",
        "CVM",
        "Agência Brasil",
        "InfoMoney",
        "Valor",
        "Valor Investe",
        "Bora Investir",
    ]

    assert get(f"/assets/b3/PETR4/news?before={page['next_before']}").status_code == 200
    key, _, before = world.news.asked
    assert key == AssetKey(Market.B3, "PETR4")
    assert before == Cursor(datetime(2026, 12, 29, 10, tzinfo=timezone.utc), 2)


def test_asset_without_news(get):
    page = get("/assets/b3/PETR4/news").json()
    assert (page["items"], page["next_before"], page["updated_at"]) == ([], None, None)


def test_crypto_has_no_official_document_sources(get):
    assert "B3" not in get("/assets/crypto/BTCUSDT/news").json()["sources"]


def test_market_headlines(get, world):
    world.news.rows = [_text(1, "2026-12-28T10:00:00+00:00")]
    page = get("/news?market=crypto").json()
    assert [item["id"] for item in page["items"]] == [1]
    assert page["sources"] == ["Agência Brasil", "InfoMoney", "Valor", "Valor Investe"]
    assert world.news.asked[0] == Market.CRYPTO


def test_headlines_of_some_topics(get, world):
    world.news.rows = [
        _text(1, "2026-12-29T10:00:00+00:00", topic="economy", label="rates", symbols=[])
    ]
    page = get("/news?topic=economy&topic=world").json()
    assert world.news.asked[3] == ["economy", "world"]
    item = page["items"][0]
    assert (item["topic"], item["label"]) == ("economy", {"id": "rates", "name": "Juros"})


def test_headline_of_two_newspapers_of_one_newsroom_comes_once(get, world):
    world.news.rows = [
        _text(1, "2026-12-29T10:00:00+00:00", title="Selic cai"),
        _text(2, "2026-12-29T10:05:00+00:00", title="Outra"),
        _text(3, "2026-12-29T10:09:00+00:00", title="Selic Cai", source="valor-investe"),
    ]
    page = get("/news?limit=3").json()
    assert [item["title"] for item in page["items"]] == ["Selic Cai", "Outra"]


def test_news_of_a_portfolio(get, world):
    world.news.rows = [
        _text(1, "2026-12-28T10:00:00+00:00", "filing", "notice"),
        _text(2, "2026-12-29T10:00:00+00:00", symbols=["VALE3"]),
    ]
    page = get(_PORTFOLIO.replace("news-highlights", "news")).json()
    assert [(item["id"], item["symbols"]) for item in page["items"]] == [(1, ["PETR4"])]
    assert world.news.asked[1] == {"PETR4", "WEGE3"}


def test_what_feels_each_label(app, get, world):
    from app.controllers import deps

    world.held = [
        {"market": "b3", "symbol": "PETR4", "asset_class": "stock"}
        | {"sector": "Petróleo, Gás e Biocombustíveis"},
        {"market": "b3", "symbol": "IVVB11", "asset_class": "etf", "sector": None},
        {"market": "b3", "symbol": "KNCR11", "asset_class": "fii", "sector": None},
    ]
    papers = MagicMock()
    papers.overview.return_value.papers = [
        MagicMock(kind="cdb", indexer="cdi"),
        MagicMock(kind="treasury", indexer="ipca"),
    ]
    for paper, name in zip(papers.overview.return_value.papers, ("CDB Exemplo", "Tesouro IPCA+")):
        paper.name = name
    app.dependency_overrides[deps.get_fixed_income_service] = lambda: papers
    path = _PORTFOLIO.replace("news-highlights", "news-labels")

    answer = get(path).json()
    found = {e["label"]["id"]: (e["symbols"], e["papers"]) for e in answer["effects"]}
    assert answer["has_fixed_income"] is True
    assert found == {
        "dollar": (["IVVB11"], []),
        "oil": (["PETR4"], []),
        "rates": (["KNCR11"], ["CDB Exemplo", "Tesouro IPCA+"]),
        "inflation": ([], ["Tesouro IPCA+"]),
        "public_accounts": ([], ["Tesouro IPCA+"]),
        "usa": (["IVVB11"], []),
    }

    papers.overview.side_effect = APIError({"code": "PGRST205", "message": "x"})
    answer = get(path).json()
    assert answer["has_fixed_income"] is False
    assert {"oil", "usa"} <= {effect["label"]["id"] for effect in answer["effects"]}


@pytest.mark.parametrize(
    ("path", "status"),
    [
        ("/assets/b3/ZZZZ3/news", 404),
        ("/assets/b3/ZZZZ3/moves", 404),
        ("/assets/b3/PETR4/news?before=ontem", 422),
        ("/assets/b3/PETR4/news?before=1-2;drop", 422),
        ("/assets/b3/PETR4/news?limit=51", 422),
        ("/news?market=nyse", 422),
        ("/news?topic=sports", 422),
    ],
)
def test_refused_requests(get, path, status):
    assert get(path).status_code == status


# Por que mexeu?


def test_move_with_what_came_out_between_the_two_closes(get, world):
    world.news.rows = [
        _text(1, "2026-12-28T20:59:00+00:00"),  # antes do fechamento anterior
        _text(2, "2026-12-28T22:10:00+00:00", "filing", "material_fact"),
        _text(3, "2026-12-29T12:00:00+00:00"),
        _text(4, "2026-12-29T14:00:00+00:00"),
        _text(5, "2026-12-29T13:00:00+00:00", "filing", "other"),
        _text(6, _CLOSE),
        _text(7, "2026-12-29T21:00:01+00:00", "filing", "material_fact"),  # depois do fechamento
        _text(8, "2026-12-29T12:00:00+00:00", symbols=["VALE3"]),
    ]
    [move] = _moves(get)
    assert (move["session_date"], move["is_latest_session"]) == ("2026-12-29", True)
    assert (move["return_pct"], move["benchmark"], move["benchmark_return_pct"]) == (-6, "IBOV", 0)
    assert [item["id"] for item in move["items"]] == [2, 5, 6, 4, 3]


def test_document_with_only_the_day_must_fit_the_whole_day(get, world):
    # 29/12 pode ter sido entregue depois do fechamento; o fim de semana cabe inteiro na
    # janela de segunda, 28/12.
    world.sessions = [day for day in world.sessions if day <= date(2026, 12, 28)]
    world.index = {day: 100.0 for day in world.sessions}
    filing = {"kind": "filing", "filing_type": "notice", "source": "cvm", "time_known": False}
    world.news.rows = [
        _text(1, "2026-12-27T03:00:00+00:00", **filing),
        _text(2, "2026-12-28T03:00:00+00:00", **filing),
    ]
    [move] = _moves(get)
    assert [item["id"] for item in move["items"]] == [1]


def test_move_without_texts_still_shows_the_comparison(get):
    [move] = _moves(get)
    assert move["items"] == []


def test_usual_day_has_no_move(get):
    assert _moves(get, "/assets/b3/WEGE3/moves") == []


def test_move_is_no_longer_the_latest_when_the_market_goes_on(get, world):
    world.index[date(2026, 12, 30)] = 100.0
    assert _moves(get)[0]["is_latest_session"] is False


def test_crypto_is_compared_with_bitcoin_and_bitcoin_with_itself(get, world):
    assert _moves(get, "/assets/crypto/ETHUSDT/moves") == []
    world.returns["ETHUSDT"] = -20
    [move] = _moves(get, "/assets/crypto/ETHUSDT/moves")
    assert (move["benchmark"], move["benchmark_return_pct"]) == ("BTC", -8)
    world.news.rows = [
        _text(1, "2026-12-29T00:00:01+00:00", symbols=["BTCUSDT"]),
        _text(2, "2026-12-30T00:00:01+00:00", symbols=["BTCUSDT"]),
    ]
    [move] = _moves(get, "/assets/crypto/BTCUSDT/moves")
    assert (move["benchmark"], move["benchmark_return_pct"]) == (None, None)
    assert [item["id"] for item in move["items"]] == [1]


# Início


def test_highlights_of_a_portfolio(get, world):
    world.news.rows = [
        _text(1, "2026-12-28T20:00:00+00:00", "filing", "material_fact"),  # antes da véspera
        _text(2, "2026-12-29T12:00:00+00:00"),
        _text(3, "2026-12-29T22:05:00+00:00", "filing", "material_fact", ["WEGE3"]),
        _text(4, "2026-12-29T23:00:00+00:00", "filing", "notice", ["WEGE3"]),
        _text(5, "2026-12-29T23:00:00+00:00", "filing", "material_fact", ["VALE3"]),
    ]
    assert get(_PORTFOLIO).json() == {
        "moves": [{"symbol": "PETR4", "session_date": "2026-12-29", "items_count": 1}],
        "material_facts": [
            {
                "symbol": "WEGE3",
                "published_at": "2026-12-29T22:05:00Z",
                "time_known": True,
                "news_id": 3,
            }
        ],
    }


def test_highlights_follow_the_last_session_with_prices(get, world):
    world.sessions = [day for day in world.sessions if day <= date(2026, 12, 28)]
    world.index = {day: 100.0 for day in world.sessions}
    assert [move["session_date"] for move in get(_PORTFOLIO).json()["moves"]] == ["2026-12-28"]


def test_highlights_of_an_empty_portfolio(get, world):
    world.held = []
    assert get(_PORTFOLIO).json() == {"moves": [], "material_facts": []}


# Banco e acesso


def test_topic_before_its_migration_answers_503(get, world):
    world.news = MagicMock()
    world.news.list_headlines.side_effect = APIError({"code": "42703", "message": "topic"})
    assert get("/news?topic=tax").status_code == 503


@pytest.mark.parametrize(
    "path", ["/assets/b3/PETR4/news", "/assets/b3/PETR4/moves", "/news", _PORTFOLIO]
)
def test_missing_tables_answer_503_and_no_token_401(app, get, world, path):
    error = APIError({"code": "PGRST205", "message": "news_items"})
    world.news = MagicMock()
    for method in ("list_for_asset", "list_headlines", "published_between"):
        getattr(world.news, method).side_effect = error
    response = get(path)
    assert (response.status_code, response.json()["detail"][:12]) == (503, "Estes dados ")

    app.dependency_overrides = {}
    assert get(path).status_code == 401
