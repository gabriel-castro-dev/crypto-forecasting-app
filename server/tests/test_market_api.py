"""Summary of the session and announced payouts, with data in memory."""

import os
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient
from postgrest.exceptions import APIError

from app.auth.verifier import UserClaims
from app.market_data.calendar import closing_reason
from app.market_data.models import BenchmarkPoint, MarketDataError
from app.market_data.providers.bcb import BcbDollar
from app.portfolio.income import Income
from app.schemas.wealth import DayChangeOut
from app.services.market_payouts import Owner, list_payouts
from app.services.market_session_service import MarketSessionService
from app.services.official_dollar import OfficialDollar
from app.services.payouts_service import PayoutsService
from config import get_settings

_MONDAY, _TUESDAY = date(2026, 12, 28), date(2026, 12, 29)
_PORTFOLIO = "8f8f0000-0000-0000-0000-000000000009"


def _utc(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)


def _row(symbol, change, volume=5e6, day=_TUESDAY):
    return {
        "symbol": symbol,
        "name": f"Empresa {symbol}",
        "asset_class": "stock",
        "trade_date": day.isoformat(),
        "close": 10.0,
        "change_pct": change,
        "financial_volume": volume,
    }


class World:
    def __init__(self):
        self.rows = [_row(f"ALTA{n}", n + 0.123) for n in range(1, 7)]
        self.rows += [_row("CAIU3", -2.0), _row("POUC3", -9.0, volume=1000)]
        self.points = {_MONDAY: 100_000.0, _TUESDAY: 100_210.0}
        self.dollar = [BenchmarkPoint(_MONDAY, 5.0), BenchmarkPoint(_TUESDAY, 5.1)]
        self.news = MagicMock()
        self.news.closing_headlines.return_value = []
        self.change = None
        self.now = _utc(30, 12)

    def service(self, shows_today=False):
        summaries, benchmarks, dollar = MagicMock(), MagicMock(), MagicMock()
        summaries.list_market.return_value = self.rows
        benchmarks.query.side_effect = lambda code, limit, end: [
            {"date": day.isoformat(), "value": value}
            for day, value in sorted(self.points.items(), reverse=True)
            if day <= end
        ][:limit]
        dollar.fetch_values.return_value = self.dollar
        return MarketSessionService(
            summaries,
            benchmarks,
            self.news,
            OfficialDollar(dollar),
            MagicMock(),
            shows_today,
            self.now,
        )

    def last(self, portfolio_id=None, **options):
        with patch("app.services.market_session_service.exchange_day", return_value=self.change):
            return self.service(**options).last(portfolio_id)


@pytest.fixture
def world():
    return World()


def test_morning_after_has_the_numbers_of_the_session(world):
    answer = world.last()
    assert (answer.status, answer.closed_session) == ("complete", _TUESDAY)
    numbers = answer.numbers
    assert (numbers.ibovespa.points, numbers.ibovespa.change_pct) == (100_210, 0.21)
    assert (numbers.dollar.rate, numbers.dollar.change_pct) == (5.1, 2.0)
    assert [(m.symbol, m.change_pct) for m in numbers.gainers] == [
        ("ALTA6", 6.12),
        ("ALTA5", 5.12),
        ("ALTA4", 4.12),
        ("ALTA3", 3.12),
    ]
    assert [m.symbol for m in numbers.losers] == ["CAIU3"]  # POUC3 quase não negociou
    assert numbers.portfolio is None


def test_evening_has_only_headlines_and_the_earlier_numbers_keep_their_date(world):
    world.now = _utc(30, 23)
    world.news.closing_headlines.return_value = [
        {
            "id": 1,
            "kind": "news",
            "source": "valor",
            "title": "Ibovespa fecha em alta",
            "url": "https://x.test/1",
            "published_at": "2026-12-30T21:10:00+00:00",
            "time_known": True,
            "topic": "market_close",
            "label": "exchange",
            "symbols": set(),
        }
    ]
    answer = world.last()
    assert (answer.status, answer.closed_session) == ("headlines_only", date(2026, 12, 30))
    assert answer.numbers.session_date == _TUESDAY
    assert [item.title for item in answer.headlines] == ["Ibovespa fecha em alta"]
    start, end, _ = world.news.closing_headlines.call_args.args
    # Do fechamento até a meia-noite de Brasília: a abertura do dia seguinte fica fora.
    assert (start, end) == (_utc(30, 21), datetime(2026, 12, 31, 3, tzinfo=timezone.utc))


def test_price_of_the_current_day_is_not_shown_without_the_contract(world):
    world.now, today = _utc(30, 23), date(2026, 12, 30)
    world.rows = [_row("ALTA3", 1.0, day=today), _row("CAIU3", -1.0, day=today)]
    answer = world.last()
    assert (answer.status, answer.numbers) == ("headlines_only", None)
    assert world.last(shows_today=True).status == "complete"


def test_day_without_session_tells_why_and_when_it_opens(world):
    world.now = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
    today = world.last().today
    assert (today.has_session, today.closed_reason) == (False, "Feriado de Ano-Novo")
    assert today.next_opening == datetime(2027, 1, 4, 13, tzinfo=timezone.utc)
    assert closing_reason(date(2027, 1, 2)) == "Fim de semana"
    assert closing_reason(date(2027, 1, 4)) is None


def test_missing_sources_leave_only_their_part_empty(world):
    world.points, world.dollar = {_MONDAY: 1.0}, [BenchmarkPoint(_MONDAY, 5.0)]
    world.news.closing_headlines.side_effect = APIError({"code": "42703", "message": "topic"})
    answer = world.last()
    assert (answer.numbers.ibovespa, answer.numbers.dollar) == (None, None)
    assert answer.headlines == []
    world.rows = []
    assert world.last().numbers is None


def test_portfolio_only_counts_in_the_same_session(world):
    item = {"symbol": "ALTA3", "name": "x", "asset_class": "stock", "change": 1.5}
    world.change = DayChangeOut(
        session_date=_TUESDAY,
        previous_date=_MONDAY,
        change=1.5,
        change_pct=0.3,
        items=[item],
        without_close=[],
    )
    assert world.last(_PORTFOLIO).numbers.portfolio.change == 1.5
    world.change = world.change.model_copy(update={"session_date": _MONDAY})
    assert world.last(_PORTFOLIO).numbers.portfolio is None


def test_line_of_the_home_screen(world):
    line = world.service().indexes()
    assert (line.session_date, line.ibovespa.change_pct, line.dollar.rate) == (_TUESDAY, 0.21, 5.1)
    # O fechamento de hoje, se já gravado, espera o dia virar.
    world.points[date(2026, 12, 30)] = 1.0
    assert world.service().indexes().session_date == _TUESDAY
    world.points = {}
    assert world.service().indexes() is None


# Dólar


def test_dollar_series_and_a_source_that_fails():
    def handler(request):
        assert "sgs.1/" in str(request.url)
        return httpx.Response(200, json=[{"data": "29/12/2026", "valor": "5.6797"}])

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert BcbDollar(client).fetch_values(date.today()) == [BenchmarkPoint(_TUESDAY, 5.6797)]

    broken = MagicMock()
    broken.fetch_values.side_effect = MarketDataError("HTTP 502")
    dollar = OfficialDollar(broken)
    assert [dollar.on(_TUESDAY), dollar.on(_TUESDAY)] == [None, None]
    assert broken.fetch_values.call_count == 1


# Proventos

_TODAY = date.today()


def _event(
    asset_id,
    symbol,
    amount="0.5",
    kind="dividend",
    approved=_TODAY,
    payment=_TODAY + timedelta(days=9),
):
    return {
        "id": asset_id,
        "asset_id": asset_id,
        "event_type": kind,
        "amount": amount,
        "record_date": (_TODAY - timedelta(days=1)).isoformat(),
        "ex_date": None,
        "payment_date": payment and payment.isoformat(),
        "approved_on": approved and approved.isoformat(),
        "source": "b3",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "asset": {"symbol": symbol, "name": symbol, "asset_class": "stock"},
    }


def _upcoming(*events):
    repo = MagicMock()
    repo.list_upcoming.return_value = list(events)
    return PayoutsService(repo).upcoming()


def _income(asset_id, gross="50.00"):
    return Income(
        asset_id=asset_id,
        kind="dividend",
        status="announced",
        quantity=Decimal(100),
        gross_amount=Decimal(gross),
        net_amount=Decimal(gross),
        tax_status="exempt",
        record_date=_TODAY - timedelta(days=1),
        payment_date=_TODAY + timedelta(days=9),
        accrual_date=_TODAY,
    )


def test_payouts_of_the_market_with_what_the_person_receives():
    upcoming = _upcoming(
        _event(1, "MINH3", approved=_TODAY - timedelta(days=3)),
        _event(2, "OUTR3"),
        _event(3, "TARD3", payment=None),
        _event(4, "FOII11", approved=None),
    )
    # TARD3 foi comprada depois da data-com: é da pessoa, mas não paga a ela.
    rows = list_payouts(upcoming, {1, 3}, [_income(1), _income(1, "99.00")])
    assert [row.symbol for row in rows] == ["OUTR3", "TARD3", "FOII11", "MINH3"]
    by_symbol = {row.symbol: row for row in rows}
    assert (by_symbol["MINH3"].you_receive, by_symbol["MINH3"].is_held) == (50, True)
    assert (by_symbol["TARD3"].you_receive, by_symbol["TARD3"].is_held) == (None, True)
    # Fundo não diz quando decidiu: vale a data-com, anterior ao dia em que lemos.
    assert by_symbol["FOII11"].announced_on == _TODAY - timedelta(days=1)

    mine = list_payouts(upcoming, set(), [_income(1)], Owner.MINE)
    assert [(row.symbol, row.is_held) for row in mine] == [("MINH3", False)]
    recent = list_payouts(upcoming, {1}, [], Owner.OTHERS, announced_since=_TODAY)
    assert [row.symbol for row in recent] == ["OUTR3", "TARD3"]


def test_net_value_per_unit_follows_the_rule_of_each_payout():
    upcoming = _upcoming(
        _event(1, "DIVI3"), _event(2, "JCPP3", kind="jcp"), _event(3, "SEMR3", kind="unspecified")
    )
    rows = {row.symbol: row for row in list_payouts(upcoming, set(), [])}
    assert (rows["DIVI3"].net_per_unit, rows["DIVI3"].tax_status) == (0.5, "exempt")
    assert (rows["JCPP3"].net_per_unit, rows["JCPP3"].tax_status) == (0.4125, "estimated")
    assert (rows["SEMR3"].net_per_unit, rows["SEMR3"].tax_status) == (None, "unknown")


# Rotas


@pytest.fixture
def client():
    from app.controllers import deps

    environment = {
        "SUPABASE_URL": "https://test-project.supabase.co",
        "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test",
    }
    with patch.dict(os.environ, environment):
        get_settings.cache_clear()
        from app.main import create_app

        app = create_app()
        world, portfolios, payouts = World(), MagicMock(), MagicMock()
        portfolios.expected_income.return_value = ({1}, [_income(1)])
        payouts.upcoming.return_value = _upcoming(_event(1, "MINH3"), _event(2, "OUTR3"))
        app.dependency_overrides = {
            deps.get_claims: lambda: UserClaims(sub="x", role="authenticated"),
            deps.get_market_session_service: lambda: world.service(),
            deps.get_portfolio_service: lambda: portfolios,
            deps.get_payouts_service: lambda: payouts,
        }
        yield TestClient(app)
    get_settings.cache_clear()


def test_routes(client):
    assert client.get("/api/v1/market/session").json()["status"] == "complete"
    assert client.get("/api/v1/market/indexes").json()["session_date"] == "2026-12-29"
    page = client.get(f"/api/v1/market/payouts?portfolio_id={_PORTFOLIO}&owner=mine").json()
    assert (page["total"], page["items"][0]["you_receive"]) == (1, 50)
    assert client.get("/api/v1/market/payouts?limit=1&offset=1").json()["items"][0]["symbol"]
    assert client.get("/api/v1/market/payouts?portfolio_id=1").status_code == 422

    client.app.dependency_overrides = {}
    for path in ("session", "indexes", "payouts"):
        assert client.get(f"/api/v1/market/{path}").status_code == 401
