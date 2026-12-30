"""The answers of the portfolio screens, with in-memory repositories."""

from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal as D
from unittest.mock import MagicMock
from uuid import UUID

import pytest
from b3_files import movements, position, trade
from inter_files import FUND, STOCK_ROWS, statement
from postgrest.exceptions import APIError
from test_income import payout

from app.market_data.models import AnnouncedSplit, LiveQuote, SplitKind
from app.portfolio.models import Transaction, TransactionKind, TransactionSource
from app.schemas.portfolio import NewTransactionIn, ResolutionIn, TransactionIn
from app.services.asset_forecasts import AssetForecasts
from app.services.portfolio_import_service import PortfolioImportService, UploadedFile
from app.services.portfolio_service import (
    NotFoundError,
    PortfolioError,
    PortfolioService,
    PossibleDuplicateError,
)

# Quarta, 30/12/2026, 9h: o último pregão fechado é o de terça, 29/12.
NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
SESSIONS = [date(2026, 12, day) for day in (21, 22, 23, 28, 29)]


def asset(asset_id, symbol, asset_class="stock", sector=None):
    return {
        "id": asset_id,
        "market": "b3",
        "symbol": symbol,
        "name": f"Empresa {symbol}",
        "asset_class": asset_class,
        "sector": sector,
    }


REGISTRY = [
    asset(1, "WEGE3", sector="Bens Industriais"),
    asset(2, "KNCR11", "fii"),
    asset(3, "AXIA3"),
]


class FakeAssets:
    def find(self, _market, symbol):
        return next((a for a in REGISTRY if a["symbol"] == symbol), None)

    def find_by_symbols(self, _market, symbols):
        return [a for a in REGISTRY if a["symbol"] in symbols]

    def find_by_ids(self, ids):
        return [a for a in REGISTRY if a["id"] in ids]


class FakePortfolios:
    def __init__(self, *transactions):
        self.rows = [replace(t, id=f"t{i}") for i, t in enumerate(transactions)]
        self.batches, self.reported = [], {}
        self.portfolios = [{"id": "p", "kind": "real"}]

    def find(self, portfolio_id):
        return next((p for p in self.portfolios if p["id"] == portfolio_id), None)

    def list_portfolios(self):
        return self.portfolios

    def transactions(self, _portfolio_id):
        return list(self.rows)

    def imports(self, _portfolio_id):
        return self.batches

    def holdings(self, batch_id):
        return self.reported[batch_id]

    def add_transaction(self, _portfolio_id, transaction):
        self.rows.append(replace(transaction, id=f"t{len(self.rows)}"))
        return self.rows[-1]

    def update_transaction(self, _portfolio_id, transaction):
        self.rows = [transaction if t.id == transaction.id else t for t in self.rows]

    def save_import(self, _portfolio_id, plan, rejected, funds=None):
        batch = f"b{len(self.batches)}"
        for row in [*plan.new, *plan.pending]:
            self.add_transaction("p", row)
        self.batches.append(
            {
                "id": batch,
                "periods": [[str(start), str(end)] for start, end in plan.periods],
                "snapshot_date": plan.holdings_date and str(plan.holdings_date),
                "created_at": batch,
            }
        )
        self.reported[batch] = [
            {"asset_id": plan.assets.get(symbol), "quantity": quantity}
            for symbol, quantity in plan.holdings.items()
        ]
        saved = {"batch_id": batch, "imported": len(plan.new) + len(plan.pending)}
        return saved | ({"funds": 2} if funds else {})

    def resolve_symbols(self, _portfolio_id, chosen):
        before = self.rows
        self.rows = [
            replace(t, asset_id=chosen[t.source_symbol])
            if t.asset_id is None and t.source_symbol in chosen
            else t
            for t in before
        ]
        return sum(old != new for old, new in zip(before, self.rows))


class FakeBars:
    def __init__(self, **closes):
        ids = {a["symbol"]: a["id"] for a in REGISTRY}
        self.series = {
            ids[symbol]: [(day, c, c) for day, c in zip(SESSIONS, values)]
            for symbol, values in closes.items()
        }

    def closes_by_asset(self, ids, start):
        return {
            i: [r for r in rows if r[0] >= start] for i, rows in self.series.items() if i in ids
        }


class FakeBenchmarks:
    def history(self, code, start):
        values = {"CDI": [0.05] * 5, "IBOV": [100.0, 101.0, 102.0, 101.0, 103.0]}[code]
        return [
            {"date": day.isoformat(), "value": value}
            for day, value in zip(SESSIONS, values)
            if day >= start
        ]


class FakePayouts:
    def __init__(self, payouts):
        self.payouts = payouts

    def list_for(self, assets):
        return {a["id"]: self.payouts.get(a["id"], []) for a in assets}


class FakeForecasts:
    """WEGE3 já tinha o aviso de risco no pregão anterior; KNCR11, não."""

    def _row(self, asset_id, day, volatility):
        return {
            "asset_id": asset_id,
            "origin_date": day,
            "horizon_sessions": 21,
            "volatility": volatility,
            "usual_volatility": 0.30,
            "volatility_is_fallback": True,
            "relative_percentile": None,
        }

    def latest(self, ids):
        return [self._row(i, "2026-12-29", 0.45) for i in ids]

    def latest_before(self, ids, day):
        assert day == "2026-12-29"
        return [self._row(i, "2026-12-28", 0.45 if i == 1 else 0.30) for i in ids]

    def ended_on(self, _ids, _day):
        return []


def buy(asset_id, day, quantity, price, kind="buy", **extra):
    return Transaction(
        asset_id=asset_id,
        kind=TransactionKind(kind),
        trade_date=date(2026, 12, day),
        quantity=D(quantity),
        price=None if price is None else D(price),
        **extra,
    )


class FakeSplits:
    """KNCR11 virou dez no pregão de 28/12."""

    def __init__(self, error=None):
        self.error = error

    def list_for(self, asset_ids):
        if self.error:
            raise self.error
        split = AnnouncedSplit(SplitKind.SPLIT, date(2026, 12, 28), D(10))
        return {2: [split]} if 2 in asset_ids else {}


class FakeLive:
    """AXIA3 a 52 agora; a fonte não conhece mais nada."""

    at = datetime(2026, 12, 30, 14, 30, tzinfo=timezone.utc)

    def __init__(self):
        self.asked = []

    def get(self, symbols):
        self.asked += symbols
        return {s: LiveQuote(D("52"), self.at, D("50")) for s in symbols if s == "AXIA3"}


def service(portfolios, payouts=None, splits=None, live=None, previous=None, **closes):
    closes = closes or {"WEGE3": [40, 41, 42, 41, 44], "KNCR11": [100, 100, 101, 102, 101]}
    return PortfolioService(
        portfolios,
        FakeAssets(),
        FakeBars(**closes),
        FakeBenchmarks(),
        AssetForecasts(FakeForecasts()),
        payouts and FakePayouts(payouts),
        splits or FakeSplits(),
        live=live,
        previous=previous,
        now=NOW,
    )


class FakeFixedIncome:
    def __init__(self, error=None):
        self.error = error

    def movements(self, _portfolio_id):
        if self.error:
            raise self.error
        return []


def importer(portfolios, fixed_income=None, funds=None):
    return PortfolioImportService(
        portfolios,
        FakeAssets(),
        service(portfolios),
        fixed_income or FakeFixedIncome(),
        funds or MagicMock(),
        date(2026, 12, 30),
    )


def test_summary():
    book = FakePortfolios(buy(1, 22, "100", "40"), buy(2, 28, "10", "100", costs=D("5")))
    summary = service(book).summary("p")
    # 100 × 44 + 10 × 101 = 5.410. No dia: 100 × 3 − 10 × 1 = 290, sobre 5.120.
    assert (summary.total, summary.invested, summary.day_change) == (5410, 5005, 290)
    assert summary.day_change_pct == 5.66
    assert summary.session_date == date(2026, 12, 29)
    assert summary.last_transaction_date == date(2026, 12, 28)
    first, second = summary.positions
    assert (first.symbol, first.average_price, first.weight_pct) == ("WEGE3", 40, 81.33)
    assert (first.day_change_pct, first.day_contribution, first.result_pct) == (7.32, 300, 10)
    assert (second.average_price, second.day_contribution) == (100.5, -10)
    # 22/12: 4.100/4.000; 23/12: 42/41; 28/12: (4.100+1.020)/(4.200+1.005); 29/12: 5.410/5.120
    assert summary.year.return_pct == 9.14
    assert summary.year.start_date == date(2026, 12, 22)
    assert summary.year.cdi_pct == 0.2  # taxas de 21, 22, 23 e 28/12
    assert summary.year.ibov_pct == 3


def test_split_without_an_entry_is_an_open_issue_and_changes_nothing():
    book = FakePortfolios(buy(1, 22, "100", "40"), buy(2, 22, "10", "1000"))
    summary = service(book).summary("p")
    (issue,) = summary.open_issues.missing_splits
    assert (issue.symbol, issue.kind, issue.ex_date, issue.ratio) == (
        *("KNCR11", "split", date(2026, 12, 28)),
        10,
    )
    assert (issue.quantity_before, issue.quantity_after, issue.entry_quantity) == (10, 100, 90)
    assert next(p for p in summary.positions if p.symbol == "KNCR11").quantity == 10

    service(book).add("p", entry(issue.kind, issue.entry_quantity, day=28, symbol="KNCR11"))
    assert service(book).summary("p").open_issues.missing_splits == []


def test_splits_of_a_simulated_portfolio_enter_by_themselves():
    book = FakePortfolios(buy(2, 22, "10", "1000"))
    book.portfolios = [{"id": "p", "kind": "simulated"}]
    assert service(book).summary("p").open_issues.missing_splits == []


def test_summary_before_the_splits_table_exists():
    book = FakePortfolios(buy(2, 22, "10", "1000"))
    missing = FakeSplits(APIError({"code": "PGRST205", "message": "asset_splits"}))
    assert service(book, splits=missing).summary("p").open_issues.missing_splits == []
    with pytest.raises(APIError):
        service(book, splits=FakeSplits(APIError({"code": "42501"}))).summary("p")


def test_empty_portfolio_and_asset_without_price():
    empty = service(FakePortfolios()).summary("p")
    assert (empty.total, empty.positions, empty.year, empty.session_date) == (0, [], None, None)
    assert service(FakePortfolios()).performance("p", "all").points == []
    assert service(FakePortfolios()).risk("p").positions_count == 0

    # Comprado hoje e ainda sem coleta: aparece, sem inventar valor.
    book = FakePortfolios(buy(3, 30, "10", "50"))
    summary = service(book).summary("p")
    assert (summary.total, summary.unpriced_count) == (0, 1)
    assert (summary.positions[0].symbol, summary.positions[0].value) == ("AXIA3", None)
    assert service(book).performance("p", "all").left_out == ["AXIA3"]


def test_asset_without_a_close_is_worth_its_price_of_the_moment():
    book, live = FakePortfolios(buy(1, 22, "100", "40"), buy(3, 23, "10", "50")), FakeLive()
    summary = service(book, live=live).summary("p")
    assert live.asked == ["AXIA3"]  # quem tem fechamento não pergunta
    assert (summary.total, summary.unpriced_count) == (4400 + 520, 0)
    axia = next(p for p in summary.positions if p.symbol == "AXIA3")
    assert (axia.price, axia.price_date, axia.price_at) == (52, date(2026, 12, 30), live.at)
    assert (axia.value, axia.result, axia.day_change_pct) == (520, 20, None)
    # A variação é do pregão de 29/12, sobre o que tinha preço nele: 44/41.
    assert (summary.session_date, summary.day_change_pct) == (date(2026, 12, 29), 7.32)


class FakePrevious:
    """AXIA3 fechou a 49, 50 e 51 nos três últimos pregões."""

    source = "yahoo"

    def get(self, symbols):
        rows = list(zip(SESSIONS[2:], (49.0, 50.0, 51.0)))
        return {"AXIA3": rows} if "AXIA3" in symbols else {}


def test_asset_that_just_arrived_gets_the_closes_of_earlier_days():
    book = FakePortfolios(buy(1, 22, "100", "40"), buy(3, 23, "100", "48"))
    summary = service(book, previous=FakePrevious()).summary("p")
    axia = next(p for p in summary.positions if p.symbol == "AXIA3")
    assert (axia.price, axia.price_date, axia.price_at) == (51, date(2026, 12, 29), None)
    assert (axia.day_change_pct, axia.result) == (2, 300)
    assert (summary.unpriced_count, summary.awaiting_prices) == (0, [])
    reading = service(book, previous=FakePrevious()).reading("p", date(2026, 11, 30))
    assert reading.bars[3][-1] == (date(2026, 12, 29), 51, 51)
    # Com o preço do dia ligado, é ele que vale para quem não está no banco.
    live = service(book, live=FakeLive(), previous=FakePrevious()).summary("p")
    axia = next(p for p in live.positions if p.symbol == "AXIA3")
    assert (axia.price, axia.price_at) == (52, FakeLive.at)
    assert live.day_change_pct == summary.day_change_pct


def test_the_price_of_the_day_never_appears_while_it_is_turned_off(monkeypatch):
    # A coleta rodada à mão à noite pode gravar o fechamento de hoje.
    monkeypatch.setattr(f"{__name__}.SESSIONS", [*SESSIONS[1:], date(2026, 12, 30)])
    book = FakePortfolios(buy(1, 22, "100", "40"))
    assert service(book).summary("p").positions[0].price_date == date(2026, 12, 29)
    assert service(book).reading("p", date(2026, 11, 30)).bars[1][-1][0] == date(2026, 12, 29)
    turned_on = service(book, live=FakeLive()).reading("p", date(2026, 11, 30))
    assert turned_on.bars[1][-1][0] == date(2026, 12, 30)


def test_return_is_hidden_while_the_main_asset_has_no_closes():
    # WEGE3 foi vendida com prejuízo; o que ficou na carteira ainda não tem fechamento.
    book = FakePortfolios(
        buy(1, 22, "100", "48"), buy(1, 23, "100", "42", kind="sell"), buy(3, 23, "100", "42")
    )
    for live in (None, FakeLive()):
        summary = service(book, live=live).summary("p")
        assert (summary.year, summary.awaiting_prices) == (None, ["AXIA3"])
    performance = service(book).performance("p", "ytd")
    assert (performance.points, performance.awaiting_prices) == ([], ["AXIA3"])
    # Com os fechamentos, o rendimento volta.
    closes = {"WEGE3": [47, 48, 42, 41, 44], "AXIA3": [42, 42, 42, 43, 44]}
    summary = service(book, **closes).summary("p")
    assert summary.year is not None and summary.awaiting_prices == []


def test_return_stays_when_what_is_missing_is_small_or_new():
    small = FakePortfolios(buy(1, 22, "100", "40"), buy(3, 23, "4", "50"))
    bought_today = FakePortfolios(buy(1, 22, "100", "40"), buy(3, 30, "100", "50"))
    for book in (small, bought_today):
        summary = service(book).summary("p")
        assert summary.year is not None and summary.awaiting_prices == []


def test_bought_today_with_price_waits_for_the_next_close():
    book = FakePortfolios(buy(1, 30, "10", "43"))
    assert service(book).summary("p").total == 440
    assert service(book).performance("p", "ytd").points == []


def test_performance_amounts_add_up():
    book = FakePortfolios(
        buy(1, 22, "100", "40"),
        buy(1, 28, "50", "41", kind="sell"),
        buy(1, 28, "100", None, kind="dividend", amount=D("12.50")),
    )
    result = service(book).performance("p", "all")
    assert (result.invested, result.market_value) == (2000, 2200)
    assert (result.realized_result, result.income_received) == (50, 12.5)
    assert result.total_result == 262.5
    assert [p.date for p in result.points] == SESSIONS
    assert (result.points[0].portfolio_pct, result.points[-1].ibov_pct) == (0, 3)
    assert not result.from_position_only


def test_position_file_alone_counts_from_its_own_day():
    opening = buy(1, 23, "100", None, "initial_position", source=TransactionSource.POSITION)
    result = service(FakePortfolios(opening)).performance("p", "all")
    assert result.from_position_only
    assert [p.date for p in result.points] == SESSIONS[2:]
    assert result.points[-1].portfolio_pct == round(100 * (44 / 42 - 1), 2)
    assert result.left_out == ["WEGE3"]  # sem preço médio, não há "você investiu"


def test_income_of_the_next_30_days_and_by_month():
    payouts = {
        2: [
            payout("fii_income", "1.05", date(2026, 12, 29), date(2027, 1, 14), "announced"),
            payout("fii_income", "1.00", date(2026, 12, 22), date(2026, 12, 28)),
            payout("fii_income", "9", date(2026, 12, 29), date(2027, 3, 1), "announced"),
        ],
        1: [
            payout(
                "other", "1", date(2026, 12, 29), date(2027, 1, 20), "announced", None, "unknown"
            ),
            payout("dividend", "2", date(2026, 12, 29), None, "announced"),
        ],
    }
    book = FakePortfolios(buy(1, 21, "10", "40"), buy(2, 21, "50", "100"))
    income = service(book, payouts).income("p")
    assert income.has_announcements
    assert (income.upcoming_30d.amount, income.upcoming_30d.has_unknown_tax) == (62.5, True)
    assert income.upcoming_30d_until == date(2027, 1, 29)
    assert [i.payment_date for i in income.upcoming][-1] is None
    assert [(m.month, m.amount) for m in income.received_by_month] == [("2026-12", 50)]
    assert not service(book).income("p").has_announcements


def test_risk_by_sector_and_class():
    book = FakePortfolios(buy(1, 22, "100", "40"), buy(2, 22, "10", "100"))
    risk = service(book).risk("p")
    assert (risk.top_position.symbol, risk.top_position.weight_pct) == ("WEGE3", 81.33)
    assert (risk.positions_count, risk.equal_weight_pct, risk.top3_weight_pct) == (2, 50, 100)
    assert [(w.sector, w.asset_class) for w in risk.sector_weights] == [
        ("Bens Industriais", None),
        (None, "fii"),
    ]
    assert risk.daily_move_pct is None  # cinco pregões não descrevem um dia comum
    assert (risk.drawdown.start_date, risk.drawdown.end_date) == (SESSIONS[2], SESSIONS[3])


def test_signals_only_of_what_is_held_and_new_ones_first():
    book = FakePortfolios(
        buy(1, 21, "10", "40"),
        buy(2, 21, "10", "100"),
        buy(3, 21, "10", "50"),
        buy(3, 22, "10", "50", kind="sell"),
    )
    signals = service(book).signals("p")
    assert [(s.symbol, s.kind, s.is_new) for s in signals] == [
        ("KNCR11", "risk_up", True),
        ("WEGE3", "risk_up", False),
    ]
    assert service(FakePortfolios()).signals("p") == []


def test_import_preview_then_result_then_difference():
    book = FakePortfolios()
    files = [
        UploadedFile(
            "movimentacao.xlsx",
            movements(
                trade("28/12/2026", "WEGE3", 180, 41.0), trade("28/12/2026", "ELET3", 40, 30.0)
            ),
        ),
        UploadedFile("posicao-2026-12-30.xlsx", position(WEGE3=200, KNCR11=5)),
    ]
    preview = importer(book).preview("p", files, [])
    assert (preview.new, preview.existing, preview.unrecognized) == (2, 0, 1)
    assert [file.report_type for file in preview.files] == ["movements", "position"]
    assert preview.unrecognized_symbols[0].suggested_symbol == "AXIA3"
    assert book.rows == []

    result = importer(book).run("p", files, [ResolutionIn(source_symbol="ELET3", later=True)])
    assert (result.imported, result.unrecognized) == (2, 1)
    issues = service(book).summary("p").open_issues
    assert issues.unrecognized[0].source_symbol == "ELET3"
    (difference,) = issues.differences
    assert (difference.symbol, difference.computed_quantity, difference.reported_quantity) == (
        "WEGE3",
        180,
        200,
    )
    adjustment = service(book).adjust("p", "WEGE3")
    assert (adjustment.quantity, adjustment.price) == (20, 41)
    assert service(book).differences("p") == []
    with pytest.raises(NotFoundError):
        service(book).adjust("p", "WEGE3")

    answer = [ResolutionIn(source_symbol="ELET3", symbol="axia3")]
    assert service(book).resolve("p", answer) == 1
    assert service(book).summary("p").open_issues.unrecognized == []

    again = importer(book).run("p", files[:1], [])
    assert (again.batch_id, again.imported, again.existing) == (None, 0, 2)


def test_one_bad_file_refuses_the_import_and_shows_in_the_preview():
    files = [
        UploadedFile("nota.pdf", b"%PDF"),
        UploadedFile("m.xlsx", movements(trade("28/12/2026", "WEGE3", 1, 41.0))),
    ]
    preview = importer(FakePortfolios()).preview("p", files, [])
    assert (preview.new, preview.files[1].error) == (1, None)
    assert "não é um PDF" in preview.files[0].error
    book = FakePortfolios()
    with pytest.raises(PortfolioError, match="não é um PDF"):
        importer(book).run("p", files, [])
    assert book.rows == []


def entry(kind, quantity, price=None, day=None, symbol="WEGE3"):
    return NewTransactionIn(
        symbol=symbol,
        kind=kind,
        quantity=quantity,
        price=price,
        trade_date=day and date(2026, 12, day),
    )


def test_manual_entries():
    book = FakePortfolios(buy(1, 22, "200", "40"))
    added = service(book).add("p", entry("buy", "10", "41.50"))
    assert (added.symbol, added.trade_date, added.price) == ("WEGE3", date(2026, 12, 30), 41.5)
    fixed = service(book).update("p", added.id, entry("buy", "12", "41.50"))
    assert (fixed.quantity, fixed.trade_date) == (12, date(2026, 12, 30))
    assert [t.kind for t in service(book).transactions("p", "WEGE3")] == ["buy", "buy"]

    for wrong, message in (
        (entry("sell", "201", "44", 29), "Você tem 200 WEGE3. Informe até 200."),
        (entry("sell", "1", "44", 21), "Você não tinha WEGE3 nesta data."),
        (entry("buy", "1", "44", 31), "futuro"),
        (entry("buy", "1", "44", symbol="XXXX3"), "Não encontramos o código XXXX3."),
    ):
        with pytest.raises(PortfolioError, match=message):
            service(book).add("p", wrong)


def sent(key=1, **changes):
    values = {"symbol": "WEGE3", "kind": "sell", "quantity": 150, "price": "44"} | changes
    return NewTransactionIn(idempotency_key=UUID(int=key), **values)


def test_entry_sent_again_is_stored_once():
    """A resposta se perdeu e a pessoa tocou em Salvar de novo."""
    book = FakePortfolios(buy(1, 22, "200", "40"))
    first = service(book).add("p", sent())
    # Depois da primeira venda sobram 50: conferir de novo recusaria a repetição.
    assert service(book).add("p", sent(price="44.00")).id == first.id
    assert len(book.rows) == 2
    for other in ({"quantity": 10}, {"kind": "buy"}, {"trade_date": date(2026, 12, 29)}):
        with pytest.raises(PortfolioError, match="já foi usada em outro lançamento"):
            service(book).add("p", sent(**other))
    service(book).add("p", sent(key=2, quantity=50))
    assert len(book.rows) == 3


def test_same_entry_sent_twice_at_the_same_time():
    """Os dois envios leem a carteira antes de qualquer um gravar."""

    class Racing(FakePortfolios):
        def add_transaction(self, portfolio_id, transaction):
            if any(t.idempotency_key == transaction.idempotency_key for t in self.rows):
                raise APIError({"code": "23505", "message": "duplicate key"})
            super().add_transaction(portfolio_id, transaction)
            return super().add_transaction(portfolio_id, transaction)

        def transactions(self, _portfolio_id):
            self.reads = getattr(self, "reads", 0) + 1
            return self.rows[:1] if self.reads == 1 else list(self.rows)

    for payload in (sent(kind="buy"), sent()):
        book = FakePortfolios(buy(1, 22, "200", "40"))
        first = service(book).add("p", payload)
        racing = Racing()
        racing.rows = book.rows
        assert service(racing).add("p", payload).id == first.id
        assert len(book.rows) == 2


def test_past_sale_cannot_leave_later_ones_without_units():
    book = FakePortfolios(buy(1, 21, "100", "40"), buy(1, 28, "80", "41", kind="sell"))
    with pytest.raises(PortfolioError, match="as vendas seguintes"):
        service(book).add("p", entry("sell", "50", "44", 23))


def test_trade_before_an_informed_position_is_explained():
    book = FakePortfolios(buy(1, 28, "200", "40", kind="initial_position"))
    with pytest.raises(PortfolioError, match="Você informou ter 200 WEGE3 em 28/12/2026"):
        service(book).add("p", entry("buy", "10", "40", 22))


def test_unknown_portfolio():
    with pytest.raises(NotFoundError):
        service(FakePortfolios()).summary("outra")


def november_sales():
    """Ganho de 6.000 acima do limite, com prazo em 30/12, o dia de ``NOW``."""
    return FakePortfolios(
        replace(buy(1, 1, "1000", "20"), trade_date=date(2025, 3, 10)),
        replace(buy(1, 1, "100", "26", "sell"), trade_date=date(2025, 12, 3)),  # +600, no limite
        replace(buy(1, 1, "900", "26", "sell"), trade_date=date(2026, 11, 3)),  # 23.400; +5.400
        buy(3, 22, "10", "30", "sell"),
    )


def test_sales_of_the_year_with_the_open_deadline():
    result = service(november_sales()).sales_tax("p")
    assert (result.year, result.stock_sales_limit) == (2026, 20000)
    assert result.first_transaction_date == date(2025, 3, 10)
    assert (len(result.months), result.years_with_sales) == (12, [2025, 2026])
    november, december = result.months[-2:]
    assert (november.month, november.stock_sales, november.stock_result) == (
        "2026-11",
        23400,
        5400,
    )
    assert november.payment_deadline == date(2026, 12, 30)
    assert [(s.symbol, s.amount, s.reason) for s in december.not_calculated] == [
        ("AXIA3", 300, "missing_history")
    ]
    assert (december.stock_result, december.is_closed, result.is_complete) == (None, False, False)
    reminder = result.reminder
    assert (reminder.month, reminder.deadline) == ("2026-11", date(2026, 12, 30))
    assert (reminder.groups, reminder.has_gain_above_limit) == (["common"], True)

    before = service(november_sales()).sales_tax("p", 2025)
    assert [m.month for m in before.months][:1] == ["2025-03"]
    assert before.months[-1].gain_within_limit == 600
    assert before.reminder == reminder


def test_summary_tells_the_deadline_and_that_there_are_sales():
    summary = service(november_sales()).summary("p")
    assert summary.has_sales
    due = summary.open_issues.sales_deadline
    assert (due.month, due.deadline) == ("2026-11", date(2026, 12, 30))
    without = service(FakePortfolios(buy(1, 22, "100", "40"))).summary("p")
    assert (without.has_sales, without.open_issues.sales_deadline) == (False, None)


def test_sales_with_another_real_portfolio_are_a_partial_account():
    book = FakePortfolios(buy(1, 22, "100", "40"))
    assert service(book).sales_tax("p").is_complete
    book.portfolios.append({"id": "s", "kind": "simulated"})
    assert service(book).sales_tax("p").warnings == []
    book.portfolios.append({"id": "q", "kind": "real"})
    result = service(book).sales_tax("p")
    assert (result.warnings, result.is_complete) == (["other_portfolios"], False)


def test_simulated_portfolio_has_no_sales_account():
    book = november_sales()
    book.portfolios = [{"id": "p", "kind": "simulated"}]
    with pytest.raises(PortfolioError, match="carteira real"):
        service(book).sales_tax("p")
    summary = service(book).summary("p")
    assert (summary.has_sales, summary.open_issues.sales_deadline) == (False, None)


def test_sales_of_an_empty_portfolio():
    result = service(FakePortfolios()).sales_tax("p")
    assert (result.months, result.years_with_sales, result.reminder) == ([], [], None)
    assert result.first_transaction_date is None
    with pytest.raises(NotFoundError):
        service(FakePortfolios()).sales_tax("outra")


def test_amortization_is_not_counted_twice_in_the_total():
    """Receber R$ 500 de volta e ver a cota cair o mesmo tanto não é lucro."""
    book = FakePortfolios(
        buy(1, 22, "100", "49"),
        buy(1, 28, "100", None, kind="amortization", amount=D("500")),
        buy(1, 28, "100", None, kind="dividend", amount=D("12.50")),
    )
    result = service(book).performance("p", "all")
    assert (result.invested, result.market_value) == (4400, 4400)
    assert (result.income_received, result.total_result) == (12.5, 12.5)


def test_real_portfolio_refuses_crypto():
    """O ativo de cripto existe no cadastro desde a primeira ordem simulada de alguém, e o
    custo em dólar entraria na soma em reais."""
    book = FakePortfolios()
    entry = TransactionIn(market="crypto", symbol="WEGE3", kind="buy", quantity=1, price=10)
    with pytest.raises(PortfolioError, match="B3"):
        service(book).add("p", entry)
    assert book.rows == []


def test_execution_already_imported_is_recognized():
    """Importou primeiro e respondeu "já executei" depois: é o mesmo negócio."""
    imported = buy(1, 28, "50", "41", kind="sell", source=TransactionSource.MOVEMENTS)
    book = FakePortfolios(buy(1, 22, "50", "40"), imported)
    executed = buy(1, 28, "50", "41", kind="sell", source=TransactionSource.ORDER)
    # Sem reconhecer, a venda seria recusada: "Você tem 0 WEGE3".
    assert service(book).check_entry("p", executed, REGISTRY[0]) == "t1"

    another = replace(executed, quantity=D(20))
    with pytest.raises(PortfolioError, match="não tinha"):
        service(book).check_entry("p", another, REGISTRY[0])


def test_execution_told_with_another_date_is_asked_about():
    """O padrão da data é hoje, e a pessoa pode responder dias depois do pregão."""
    imported = buy(1, 21, "50", "41", kind="sell", source=TransactionSource.MOVEMENTS)
    book = FakePortfolios(buy(1, 1, "50", "40"), imported)
    late = buy(1, 30, "50", "41", kind="sell", source=TransactionSource.ORDER)

    def check(executed, since=date(2026, 12, 21)):
        return service(book).check_entry("p", executed, REGISTRY[0], since=since)

    with pytest.raises(PossibleDuplicateError, match="venda de 50 WEGE3 em 21/12/2026") as asked:
        check(late)
    assert asked.value.trade_date == date(2026, 12, 21)
    assert check(replace(late, trade_date=asked.value.trade_date)) == "t1"

    # Negócio de antes da ordem, ou que a pessoa disse ser outro: vale a regra de sempre.
    for since in (date(2026, 12, 22), None):
        with pytest.raises(PortfolioError, match="Você não tinha WEGE3") as refused:
            check(late, since)
        assert not isinstance(refused.value, PossibleDuplicateError)


def test_two_executions_that_b3_summed_in_one_row():
    book = FakePortfolios(
        buy(1, 28, "150", "41", source=TransactionSource.MOVEMENTS),
        buy(1, 28, "100", "41", source=TransactionSource.ORDER),
    )
    executed = buy(1, 28, "50", "41", source=TransactionSource.ORDER)
    assert service(book).check_entry("p", executed, REGISTRY[0]) == "t0"


def _with_a_paper():
    return UploadedFile(
        "movimentacao.xlsx",
        movements(
            trade("30/12/2026", "WEGE3", 20, 45.8),
            ("Credito", "01/12/2026", "APLICAÇÃO", "CDB - CDB0000TEST", 500, 1, 500),
        ),
    )


def test_import_shows_fixed_income():
    preview = importer(FakePortfolios()).preview("p", [_with_a_paper()], [])
    assert (preview.new, preview.fixed_income.new, preview.files[0].ignored) == (1, 1, 0)
    line = preview.fixed_income.lines[0]
    assert (line.code, line.kind, line.amount) == ("CDB0000TEST", "application", 500)


def test_import_of_shares_works_before_the_fixed_income_migration():
    book = FakePortfolios()
    imports = importer(book, FakeFixedIncome(APIError({"code": "PGRST205"})))
    preview = imports.preview("p", [_with_a_paper()], [])
    assert (preview.new, preview.fixed_income) == (1, None)
    (left_out,) = preview.files[0].left_out
    assert left_out.count == 1 and "ainda não disponível" in left_out.reason
    assert imports.run("p", [_with_a_paper()], []).imported == 1


def test_statement_of_funds_goes_with_the_spreadsheet_in_one_import():
    portfolios, funds = FakePortfolios(), MagicMock()
    funds.describe_import.return_value = []
    funds.plan_import.return_value.plan.is_empty = False
    funds.save_import.return_value = {"batch_id": "so-fundos", "imported": 2}
    service_ = importer(portfolios, funds=funds)
    pdf = UploadedFile("extrato.PDF", statement((FUND, STOCK_ROWS)))
    sheet = UploadedFile("mov.xlsx", movements(trade("11/12/2026", "WEGE3", 20, 45.8)))

    assert service_.preview("p", [pdf], []).files[0].report_type == "funds"
    result = service_.run("p", [pdf], [])
    assert (result.batch_id, result.imported, result.fund_movements) == ("so-fundos", 0, 2)
    result = service_.run("p", [pdf, sheet], [])
    assert (result.imported, result.fund_movements) == (1, 2)
    funds.save_import.assert_called_once()  # com a planilha, os dois vão na mesma chamada


def test_import_works_before_the_funds_migration():
    funds = MagicMock()
    funds.plan_import.side_effect = APIError({"code": "PGRST205"})
    portfolios = FakePortfolios()
    service_ = importer(portfolios, funds=funds)
    pdf = UploadedFile("extrato.pdf", statement((FUND, STOCK_ROWS)))
    sheet = UploadedFile("mov.xlsx", movements(trade("11/12/2026", "WEGE3", 20, 45.8)))

    preview = service_.preview("p", [pdf, sheet], [])
    assert (preview.new, preview.funds) == (1, [])
    assert "ainda não recebe extrato de fundos" in preview.files[0].error
    with pytest.raises(PortfolioError, match="ainda não recebe"):
        service_.run("p", [pdf, sheet], [])
    assert portfolios.transactions("p") == []
    assert service_.run("p", [sheet], []).imported == 1
