"""What the portfolio screens show, put together from transactions, prices and payouts."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Collection
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Protocol

import pandas as pd
from postgrest.exceptions import APIError

from app.market_data.calendar import closed_sessions
from app.market_data.models import AnnouncedSplit, Benchmark, LiveQuote, Market
from app.portfolio import risk
from app.portfolio.b3_format import RENAMED
from app.portfolio.importing import (
    Difference,
    describe_unknown,
    find_differences,
    find_imported,
    find_lookalike,
)
from app.portfolio.income import Income, build_income
from app.portfolio.ledger import Position, QuantityTimeline, positions_at, walk
from app.portfolio.models import Transaction, TransactionKind, TransactionSource
from app.portfolio.performance import (
    PortfolioHistory,
    Prices,
    accumulate,
    cdi_accumulated,
    index_accumulated,
)
from app.portfolio.sales_tax import (
    LeftOut,
    SalesMonth,
    open_deadline,
    sales_by_month,
    stock_sales_limit,
)
from app.portfolio.splits import find_missing_splits
from app.repositories.assets_repository import AssetsRepository
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.repositories.daily_bars_repository import DailyBarsRepository
from app.repositories.errors import UNIQUE_VIOLATION, is_missing_table
from app.repositories.portfolio_repository import PortfolioRepository
from app.schemas import portfolio as out
from app.services.asset_forecasts import AssetForecasts
from app.services.current_quotes import trade_day
from app.services.live_quotes import LiveQuotes
from app.services.previous_closes import PreviousCloses

_BRASILIA = timezone(timedelta(hours=-3))
# Folga para achar o último fechamento antes do começo, mesmo com feriados seguidos.
_PRICE_LOOKBACK = timedelta(days=15)
_UPCOMING = timedelta(days=30)
# Até esta parte do custo pode faltar no rendimento sem mudar a conclusão da pessoa.
_MAX_LEFT_OUT = Decimal("0.05")
_TRADES = {TransactionKind.BUY, TransactionKind.SELL}

# (data, fechamento, fechamento ajustado) em ordem crescente, por ativo.
Bars = dict[int, list[tuple[date, float, float]]]


class PortfolioError(Exception):
    """A request the portfolio rules refuse; the message is shown to the person."""


class PossibleDuplicateError(PortfolioError):
    """An imported row looks like the trade being told; only the person can say if it is.

    Attributes:
        trade_date: Session of the imported row.
    """

    def __init__(self, message: str, trade_date: date):
        super().__init__(message)
        self.trade_date = trade_date


class NotFoundError(PortfolioError):
    """The portfolio, asset or entry does not exist, or belongs to someone else."""


class PayoutSource(Protocol):
    def list_for(self, assets: Collection[dict]) -> dict[int, list[dict]]: ...


class SplitSource(Protocol):
    def list_for(self, asset_ids: Collection[int]) -> dict[int, list[AnnouncedSplit]]: ...


@dataclass(frozen=True, slots=True)
class _Book:
    """A portfolio loaded from the database."""

    id: str
    name: str
    is_simulated: bool
    transactions: list[Transaction]
    assets: dict[int, dict]
    imports: list[dict]


@dataclass(frozen=True, slots=True)
class PortfolioReading:
    """What the exchange part of a portfolio is worth over time.

    Attributes:
        assets: Registry of every asset that was ever in it, by id.
        held: Position of each asset with quantity today.
        bars: ``(day, close, adjusted close)`` by asset; assets without prices are absent.
        sessions: Closed sessions with prices, oldest first.
    """

    name: str
    is_simulated: bool
    transactions: list[Transaction]
    assets: dict[int, dict]
    held: dict[int, Position]
    bars: Bars
    sessions: list[date]
    income: list[Income]
    history: PortfolioHistory


@dataclass(frozen=True, slots=True)
class PortfolioReview:
    """What may deserve a notice in one real portfolio."""

    assets: dict[int, dict]
    held: dict[int, Position]
    held_since: dict[int, date]
    income: list[Income]
    differences: list[out.DifferenceOut]


@dataclass(frozen=True, slots=True)
class _Curve:
    """Accumulated returns, as fractions, on the same sessions."""

    sessions: list[date]
    portfolio: list[float]
    cdi: list[float]
    ibov: list[float | None]


class PortfolioService:
    """
    Args:
        live: Prices of the day; ``None`` when they are turned off, and then only closes of
            earlier days are used.
        previous: Closes for assets that the database does not have yet.
    """

    def __init__(
        self,
        portfolios: PortfolioRepository,
        assets: AssetsRepository,
        bars: DailyBarsRepository,
        benchmarks: BenchmarksRepository,
        forecasts: AssetForecasts,
        payouts: PayoutSource | None = None,
        splits: SplitSource | None = None,
        live: LiveQuotes | None = None,
        previous: PreviousCloses | None = None,
        now: datetime | None = None,
    ):
        self._portfolios = portfolios
        self._assets = assets
        self._bars = bars
        self._benchmarks = benchmarks
        self._forecasts = forecasts
        self._payouts = payouts
        self._splits = splits
        self._live = live
        self._previous = previous
        self._now = now or datetime.now(timezone.utc)
        self._today = self._now.astimezone(_BRASILIA).date()

    # Telas

    def summary(self, portfolio_id: str) -> out.SummaryOut:
        book = self._open(portfolio_id)
        year_start = self._today.replace(month=1, day=1)
        prices, unstored = self._closes(book, year_start)
        income, _ = self._income(book)
        history = _history(book, prices, income)
        sessions = self._sessions(prices)
        positions = positions_at(book.transactions)
        held = {asset_id: p for asset_id, p in positions.items() if p.quantity}

        contributions, previous = {}, None
        if len(sessions) > 1:
            previous = sessions[-2]
            contributions = history.day_contributions(previous, sessions[-1])
        quotes = self._live_quotes(book, [i for i in held if i in unstored])
        current = prices | {i: [(trade_day(q), float(q.price))] for i, q in quotes.items()}
        values = {i: _value(p, current[i]) for i, p in held.items() if current.get(i)}
        total = sum(values.values())
        closed_total = sum(_value(p, prices[i]) for i, p in held.items() if prices.get(i))
        day_change = sum(contributions.values()) if contributions else None
        awaiting = self._awaiting_prices(book, prices)
        curve = None if awaiting else self._curve(book, history, sessions, year_start)
        months = [] if book.is_simulated else self._sales_months(book)
        due = open_deadline(months, self._today)
        rows = [
            _position_row(
                book.assets[asset_id],
                position,
                current.get(asset_id, []),
                quotes[asset_id].at if asset_id in quotes else None,
                previous,
                contributions.get(asset_id),
                total,
            )
            for asset_id, position in held.items()
        ]
        return out.SummaryOut(
            total=_money(total),
            invested=_money(sum(p.cost for p in held.values() if p.cost is not None)),
            day_change=_money(day_change),
            day_change_pct=_day_percent(day_change, closed_total),
            session_date=sessions[-1] if sessions else None,
            last_transaction_date=_last_transaction_date(book),
            unpriced_count=len(held) - len(values),
            positions=sorted(rows, key=lambda row: (-(row.value or 0), row.symbol)),
            year=curve
            and out.YearOut(
                start_date=max(year_start, history.first_day),
                return_pct=_percent(curve.portfolio[-1]),
                cdi_pct=_percent(curve.cdi[-1]),
                ibov_pct=_percent(curve.ibov[-1]),
            ),
            awaiting_prices=awaiting,
            has_sales=any(_has_sales(month) for month in months),
            open_issues=out.OpenIssuesOut(
                unrecognized=self._unrecognized(book),
                differences=self._differences(book),
                missing_splits=self._missing_splits(book),
                sales_deadline=due
                and out.SalesDeadlineOut(month=due.month, deadline=due.payment_deadline),
            ),
        )

    def performance(self, portfolio_id: str, period: out.Period) -> out.PerformanceOut:
        book = self._open(portfolio_id)
        start = self._period_start(period)
        prices, _ = self._closes(book, start)
        income, _ = self._income(book)
        history = _history(book, prices, income)
        awaiting = self._awaiting_prices(book, prices)
        curve = None if awaiting else self._curve(book, history, self._sessions(prices), start)
        positions = positions_at(book.transactions)
        complete = {
            asset_id: p
            for asset_id, p in positions.items()
            if p.quantity and p.cost is not None and prices.get(asset_id)
        }
        invested = float(sum(p.cost for p in complete.values()))
        market_value = sum(_value(p, prices[i]) for i, p in complete.items())
        realized = float(sum(p.realized for p in positions.values()))
        # Amortização já baixou o custo: como provento, entraria duas vezes no resultado.
        returned = sum(step.cost_returned for step in walk(book.transactions))
        received = float(sum(i.known_amount for i in income if i.status == "paid") - returned)
        moves = [t for t in book.transactions if t.asset_id and not t.kind.is_cash]
        first_day = history.first_day
        return out.PerformanceOut(
            period=period,
            start_date=first_day and max(first_day, start or first_day),
            from_position_only=bool(moves)
            and all(t.source is TransactionSource.POSITION for t in moves),
            points=[
                out.PerformancePointOut(
                    date=day,
                    portfolio_pct=_percent(portfolio),
                    cdi_pct=_percent(cdi),
                    ibov_pct=_percent(ibov),
                )
                for day, portfolio, cdi, ibov in zip(
                    curve.sessions, curve.portfolio, curve.cdi, curve.ibov
                )
            ]
            if curve
            else [],
            awaiting_prices=awaiting,
            invested=_money(invested),
            market_value=_money(market_value),
            realized_result=_money(realized),
            income_received=_money(received),
            total_result=_money(market_value - invested + realized + received),
            left_out=sorted(
                book.assets[i]["symbol"]
                for i, p in positions.items()
                if p.quantity and i not in complete
            ),
        )

    def income(self, portfolio_id: str) -> out.PortfolioIncomeOut:
        book = self._open(portfolio_id)
        entries, has_announcements = self._income(book)
        until = self._today + _UPCOMING
        announced = [i for i in entries if i.status == "announced"]
        paid = [i for i in entries if i.status == "paid"]
        by_month: dict[str, list[Income]] = defaultdict(list)
        for entry in paid:
            by_month[f"{entry.payment_date:%Y-%m}"].append(entry)
        return out.PortfolioIncomeOut(
            has_announcements=has_announcements,
            upcoming_30d=out.IncomeTotalOut(
                **_total(i for i in announced if i.payment_date and i.payment_date <= until)
            ),
            upcoming_30d_until=until,
            # Sem data de pagamento definida, no fim.
            upcoming=[
                _income_row(i, book.assets)
                for i in sorted(announced, key=lambda i: i.payment_date or date.max)
            ],
            received=[
                _income_row(i, book.assets)
                for i in sorted(paid, key=lambda i: i.payment_date, reverse=True)
            ],
            received_by_month=[
                out.IncomeMonthOut(month=month, **_total(by_month[month]))
                for month in sorted(by_month)
            ],
        )

    def risk(self, portfolio_id: str) -> out.RiskOut:
        book = self._open(portfolio_id)
        year_ago = self._period_start("12m")
        bars, _ = self._read_bars(book, year_ago - _PRICE_LOOKBACK)
        prices = _only_closes(bars)
        values = {
            asset_id: _value(position, prices[asset_id])
            for asset_id, position in positions_at(book.transactions).items()
            if position.quantity and prices.get(asset_id)
        }
        total = sum(values.values())
        if not total:
            return out.RiskOut(positions_count=0, sector_weights=[], class_weights=[])

        weights = sorted(((v / total, i) for i, v in values.items()), reverse=True)
        by_sector: dict[tuple, float] = defaultdict(float)
        by_class: dict[tuple, float] = defaultdict(float)
        for weight, asset_id in weights:
            asset = book.assets[asset_id]
            sector = asset.get("sector")
            by_sector[(sector, None if sector else asset["asset_class"])] += weight
            by_class[(None, asset["asset_class"])] += weight

        # Preço ajustado: provento pago não é queda.
        adjusted = {i: [(day, adj) for day, _, adj in bars[i]] for i in values}
        changes = risk.daily_changes(values, adjusted)
        ibov = self._benchmark(Benchmark.IBOV, year_ago - _PRICE_LOOKBACK)
        beta, move = risk.beta(changes, ibov), risk.typical_move(changes)

        income, _ = self._income(book)
        curve = self._curve(
            book, _history(book, prices, income), self._sessions(prices), year_ago, ibov=ibov
        )
        fall = curve and risk.max_drawdown(curve.sessions, curve.portfolio)
        return out.RiskOut(
            positions_count=len(values),
            top_position=out.TopPositionOut(
                symbol=book.assets[weights[0][1]]["symbol"], weight_pct=_percent(weights[0][0])
            ),
            top3_weight_pct=_percent(sum(weight for weight, _ in weights[:3])),
            equal_weight_pct=_percent(1 / len(values)),
            sector_weights=_weight_rows(by_sector),
            class_weights=_weight_rows(by_class),
            daily_move_pct=_percent(move),
            daily_move_amount=None if move is None else _money(move * total),
            drop_if_ibov_minus_10_pct=None if beta is None else _percent(-0.10 * beta),
            drawdown=fall
            and out.DrawdownOut(
                max_drawdown_pct=_percent(fall.change),
                start_date=fall.start,
                end_date=fall.end,
                to_recover_pct=_percent(fall.to_recover),
            ),
        )

    def sales_tax(self, portfolio_id: str, year: int | None = None) -> out.SalesTaxOut:
        """Sales of ``year`` (the current one, by default) against the stock limit."""
        book = self._open(portfolio_id)
        if book.is_simulated:
            raise PortfolioError("Vendas e imposto só existem na carteira real.")
        year = year or self._today.year
        months = self._sales_months(book)
        due = open_deadline(months, self._today)
        real = [p for p in self._portfolios.list_portfolios() if p["kind"] == "real"]
        # O limite e o preço médio são da pessoa, somando todas as carteiras.
        others = ["other_portfolios"] if len(real) > 1 else []
        shown = [m for m in months if _year(m) == year]
        return out.SalesTaxOut(
            as_of=self._today,
            year=year,
            first_transaction_date=min((t.trade_date for t in book.transactions), default=None),
            stock_sales_limit=stock_sales_limit(date(year, 12, 31)),
            months=[_sales_month_row(m, book.assets) for m in shown],
            years_with_sales=sorted({_year(m) for m in months if _has_sales(m)}),
            reminder=due
            and out.SalesReminderOut(
                month=due.month,
                deadline=due.payment_deadline,
                groups=due.groups_with_gain,
                has_gain_above_limit=due.has_gain_above_limit,
            ),
            warnings=[*others, *sorted({w for m in shown for w in m.warnings})],
            is_complete=not others and all(m.is_complete and not m.warnings for m in months),
        )

    def signals(self, portfolio_id: str) -> list[out.PortfolioSignalOut]:
        """Signals of what is held, new ones first."""
        book = self._open(portfolio_id)
        held = [i for i, p in positions_at(book.transactions).items() if p.quantity]
        found = self._forecasts.signals_since_previous(held)
        rows = [
            out.PortfolioSignalOut(
                symbol=book.assets[asset_id]["symbol"],
                name=book.assets[asset_id]["name"],
                is_new=is_new,
                **signal.model_dump(),
            )
            for asset_id, signals in found.items()
            for signal, is_new in signals
        ]
        return sorted(rows, key=lambda row: (not row.is_new, row.symbol))

    def held_assets(self, portfolio_id: str) -> list[dict]:
        """Registry of every asset with quantity today."""
        book = self._open(portfolio_id)
        return [book.assets[i] for i, p in positions_at(book.transactions).items() if p.quantity]

    def expected_income(self, portfolio_id: str) -> tuple[set[int], list[Income]]:
        """Assets held today and what each announced payout should bring."""
        book = self._open(portfolio_id)
        income, _ = self._income(book)
        return set(_held(book)), [entry for entry in income if entry.status == "announced"]

    def reading(self, portfolio_id: str, start: date | None) -> PortfolioReading:
        """Prices since a little before ``start``, or before the first transaction, and
        everything built from them."""
        book = self._open(portfolio_id)
        if start is None:
            days = (t.trade_date for t in book.transactions if t.asset_id)
            start = min(days, default=self._today)
        bars, _ = self._read_bars(book, start - _PRICE_LOOKBACK)
        income, _ = self._income(book)
        prices = _only_closes(bars)
        return PortfolioReading(
            name=book.name,
            is_simulated=book.is_simulated,
            transactions=book.transactions,
            assets=book.assets,
            held=_held(book),
            bars=bars,
            sessions=self._sessions(prices),
            income=income,
            history=_history(book, prices, income),
        )

    def review_real(self) -> dict[str, PortfolioReview]:
        """Every real portfolio of the person, by id, without reading prices."""
        reviews = {}
        for portfolio in self._portfolios.list_portfolios():
            if portfolio["kind"] != "real":
                continue
            book = self._load(portfolio)
            income, _ = self._income(book)
            since: dict[int, date] = {}
            for transaction in book.transactions:
                if transaction.asset_id and not transaction.kind.is_cash:
                    since.setdefault(transaction.asset_id, transaction.trade_date)
            reviews[book.id] = PortfolioReview(
                assets=book.assets,
                held=_held(book),
                held_since=since,
                income=income,
                differences=self._differences(book),
            )
        return reviews

    # Diferenças com a B3 e códigos sem ativo

    def differences(self, portfolio_id: str) -> list[out.DifferenceOut]:
        return self._differences(self._open(portfolio_id))

    def adjust(self, portfolio_id: str, symbol: str) -> out.TransactionOut:
        """Accept the quantity B3 informed, with an entry at the current average price."""
        self.require_real(portfolio_id)
        book = self._open(portfolio_id)
        found, day = self._find_differences(book)
        difference = next((d for d in found if book.assets[d.asset_id]["symbol"] == symbol), None)
        if difference is None:
            raise NotFoundError(f"Não há diferença em {symbol}.")
        average = (
            positions_at(book.transactions, day).get(difference.asset_id, Position()).average_price
        )
        adjustment = Transaction(
            asset_id=difference.asset_id,
            kind=TransactionKind.ADJUSTMENT,
            trade_date=day,
            quantity=difference.reported_quantity - difference.computed_quantity,
            price=average and average.quantize(Decimal("1e-8")),
        )
        return _transaction_row(
            self._portfolios.add_transaction(portfolio_id, adjustment), book.assets
        )

    def resolve(self, portfolio_id: str, resolutions: list[out.ResolutionIn]) -> int:
        self.require_real(portfolio_id)
        return self._portfolios.resolve_symbols(portfolio_id, self.chosen_assets(resolutions))

    def chosen_assets(self, resolutions: list[out.ResolutionIn]) -> dict[str, int]:
        """Asset id for each code the person answered."""
        wanted = {r.source_symbol: r.symbol for r in resolutions if r.symbol}
        rows = self._assets.find_by_symbols(Market.B3, set(wanted.values()))
        ids = {row["symbol"]: row["id"] for row in rows}
        for symbol in wanted.values():
            if symbol not in ids:
                raise NotFoundError(f"Não encontramos o código {symbol}.")
        return {source: ids[symbol] for source, symbol in wanted.items()}

    # Lançamentos

    def check_entry(
        self, portfolio_id: str, entry: Transaction, asset: dict, since: date | None = None
    ) -> str | None:
        """Refuse a purchase or sale that the history of the portfolio contradicts.

        Args:
            since: First session on which the trade may have happened. ``None`` when the
                person said that it is not the one an imported row describes.

        Returns:
            Id of the imported row that already describes this trade, which the entry must
            replace.

        Raises:
            PossibleDuplicateError: When a row since ``since`` differs only in the date.
            PortfolioError: With the reason, written for the person.
        """
        transactions = self._portfolios.transactions(portfolio_id)
        imported = find_imported(entry, transactions)
        if imported is None and since is not None:
            similar = find_lookalike(entry, transactions, since)
            if similar:
                trade = "compra" if entry.kind is TransactionKind.BUY else "venda"
                raise PossibleDuplicateError(
                    f"Você já importou da B3 a {trade} de {_units(entry.quantity)} "
                    f"{asset['symbol']} em {similar.trade_date:%d/%m/%Y}. Se é este negócio, "
                    "use essa data.",
                    similar.trade_date,
                )
        self._check(entry, [t for t in transactions if t is not imported], asset)
        return imported and imported.id

    def transactions(self, portfolio_id: str, symbol: str | None) -> list[out.TransactionOut]:
        book = self._open(portfolio_id)
        rows = [_transaction_row(t, book.assets) for t in reversed(book.transactions)]
        return [row for row in rows if symbol in (None, row.symbol, row.source_symbol)]

    def add(self, portfolio_id: str, payload: out.NewTransactionIn) -> out.TransactionOut:
        """Store an entry. Repeating the key gives back the same one.

        Raises:
            PortfolioError: When the entry contradicts the history, or the key was used in
                another entry.
        """
        self.require_real(portfolio_id)
        entry, asset = self._entry(payload)
        if payload.idempotency_key:
            entry = replace(entry, idempotency_key=str(payload.idempotency_key))
        has_day = payload.trade_date is not None
        transactions = self._portfolios.transactions(portfolio_id)
        stored = _same_entry(entry, transactions, has_day)
        if stored is None:
            try:
                self._check(entry, transactions, asset)
                stored = self._portfolios.add_transaction(portfolio_id, entry)
            except (PortfolioError, APIError) as error:
                if isinstance(error, APIError) and error.code != UNIQUE_VIOLATION:
                    raise
                # O primeiro envio de um toque duplo pode ter acabado de gravar.
                stored = _same_entry(entry, self._portfolios.transactions(portfolio_id), has_day)
                if stored is None:
                    raise
        return _transaction_row(stored, {asset["id"]: asset})

    def update(
        self, portfolio_id: str, transaction_id: str, payload: out.TransactionIn
    ) -> out.TransactionOut:
        self.require_real(portfolio_id)
        book = self._open(portfolio_id)
        current = next((t for t in book.transactions if t.id == transaction_id), None)
        if current is None:
            raise NotFoundError("Lançamento não encontrado.")
        if current.kind.is_cash:
            raise PortfolioError("Provento importado não pode ser editado. Você pode excluir.")
        entry, asset = self._entry(payload, default_day=current.trade_date)
        others = [t for t in book.transactions if t.id != transaction_id]
        self._check(entry, others, asset)
        changed = replace(
            current,
            asset_id=entry.asset_id,
            kind=entry.kind,
            trade_date=entry.trade_date,
            quantity=entry.quantity,
            price=entry.price,
            costs=entry.costs,
        )
        self._portfolios.update_transaction(portfolio_id, changed)
        return _transaction_row(changed, {asset["id"]: asset})

    def delete(self, portfolio_id: str, transaction_id: str) -> None:
        self.require_real(portfolio_id)
        if not self._portfolios.delete_transaction(portfolio_id, transaction_id):
            raise NotFoundError("Lançamento não encontrado.")

    def _entry(
        self, payload: out.TransactionIn, default_day: date | None = None
    ) -> tuple[Transaction, dict]:
        if payload.market is not Market.B3:
            # O total soma em reais, e o custo de cripto é em dólar.
            raise PortfolioError("Por enquanto, a carteira reúne só investimentos da B3.")
        asset = self._assets.find(payload.market, payload.symbol)
        if asset is None:
            raise NotFoundError(f"Não encontramos o código {payload.symbol}.")
        entry = Transaction(
            asset_id=asset["id"],
            kind=TransactionKind(payload.kind),
            trade_date=payload.trade_date or default_day or self._today,
            quantity=payload.quantity,
            price=payload.price,
            costs=payload.costs,
        )
        return entry, asset

    def _check(self, entry: Transaction, others: list[Transaction], asset: dict) -> None:
        """Refuse what would silently not count or could not have happened."""
        symbol = asset["symbol"]
        if entry.trade_date > self._today:
            raise PortfolioError("A data não pode ser no futuro.")
        if entry.kind not in _TRADES:
            return
        for other in others:
            if (
                other.asset_id == entry.asset_id
                and other.kind is TransactionKind.INITIAL_POSITION
                and other.source is not TransactionSource.POSITION
                and other.trade_date > entry.trade_date
            ):
                raise PortfolioError(
                    f"Você informou ter {_units(other.quantity)} {symbol} em "
                    f"{other.trade_date:%d/%m/%Y}, e isso já inclui o que veio antes. "
                    "Para mudar, edite aquele lançamento."
                )
        if entry.kind is TransactionKind.SELL:
            held = QuantityTimeline(others).on(entry.asset_id, entry.trade_date)
            if entry.quantity > held:
                raise PortfolioError(
                    f"Você tem {_units(held)} {symbol}. Informe até {_units(held)}."
                    if held
                    else f"Você não tinha {symbol} nesta data."
                )
            before, after = (
                positions_at(rows)[entry.asset_id].has_missing_history
                for rows in (others, [*others, entry])
            )
            if after and not before:
                raise PortfolioError(
                    f"Com esta venda, as vendas seguintes de {symbol} passam do que você tinha."
                )

    # Leitura

    def _require(self, portfolio_id: str) -> dict:
        portfolio = self._portfolios.find(portfolio_id)
        if portfolio is None:
            raise NotFoundError("Carteira não encontrada.")
        return portfolio

    def require_real(self, portfolio_id: str) -> None:
        """Refuse to write by hand in a simulated portfolio; the database refuses it too."""
        if self._require(portfolio_id).get("kind") == "simulated":
            raise PortfolioError("A carteira simulada só muda com ordens simuladas.")

    def _open(self, portfolio_id: str) -> _Book:
        return self._load(self._require(portfolio_id))

    def _load(self, portfolio: dict) -> _Book:
        portfolio_id = portfolio["id"]
        transactions = self._portfolios.transactions(portfolio_id)
        imports = self._portfolios.imports(portfolio_id)
        ids = {t.asset_id for t in transactions if t.asset_id}
        assets = {row["id"]: row for row in self._assets.find_by_ids(ids)}
        is_simulated = portfolio.get("kind") == "simulated"
        name = portfolio.get("name", "")
        return _Book(portfolio_id, name, is_simulated, transactions, assets, imports)

    def _closes(self, book: _Book, start: date | None) -> tuple[dict[int, Prices], set[int]]:
        """Closes from a little before ``start``, or before the first transaction, and the
        assets that the database does not have yet."""
        days = [t.trade_date for t in book.transactions if t.asset_id]
        if not days:
            return {}, set()
        first = min(days) if start is None else max(min(days), start)
        # Compra de hoje ainda precisa do último fechamento.
        first = min(first, self._today)
        bars, unstored = self._read_bars(book, first - _PRICE_LOOKBACK)
        return _only_closes(bars), unstored

    def _read_bars(self, book: _Book, start: date) -> tuple[Bars, set[int]]:
        """Bars since ``start`` and the assets without any in the database, whose closes come
        from the source when it has them. Assets without prices are absent."""
        stored = self._bars.closes_by_asset(book.assets.keys(), start)
        if self._live is None:
            # O preço do dia não aparece nem quando a coleta já o gravou (ADR-0015).
            stored = {
                i: [bar for bar in rows if bar[0] < self._today] for i, rows in stored.items()
            }
        bars = {asset_id: rows for asset_id, rows in stored.items() if rows}
        unstored = book.assets.keys() - bars.keys()
        if unstored and self._previous:
            symbols = {book.assets[i]["symbol"]: i for i in unstored}
            for symbol, closes in self._previous.get(symbols).items():
                # Sem o ajuste por proventos: a coleta de amanhã o traz.
                if rows := [(day, close, close) for day, close in closes if day >= start]:
                    bars[symbols[symbol]] = rows
        return bars, unstored

    def _live_quotes(self, book: _Book, asset_ids: list[int]) -> dict[int, LiveQuote]:
        """Delayed price of the assets without a stored close; empty when it is turned off."""
        if self._live is None or not asset_ids:
            return {}
        symbols = {i: book.assets[i]["symbol"] for i in asset_ids}
        found = self._live.get(symbols.values())
        return {i: found[symbol] for i, symbol in symbols.items() if symbol in found}

    def _awaiting_prices(self, book: _Book, prices: dict[int, Prices]) -> list[str]:
        """Assets held whose missing closes would make the return of the portfolio false.

        The return only knows assets with closes. When the main ones have none, it would
        show the result of what was already sold as if it were the whole portfolio.
        """
        day = closed_sessions(self._now)[-1]  # comprado depois disso ainda não rendeu nada
        held = {i: p for i, p in positions_at(book.transactions, day).items() if p.quantity}
        missing = [i for i in held if not prices.get(i)]
        if not missing:
            return []
        costs = {i: p.cost for i, p in held.items()}
        known = None not in costs.values()
        if known and sum(costs[i] for i in missing) <= _MAX_LEFT_OUT * sum(costs.values()):
            return []
        return sorted(book.assets[i]["symbol"] for i in missing)

    def _sessions(self, prices: dict[int, Prices]) -> list[date]:
        """Closed sessions with prices already collected."""
        days = [day for series in prices.values() for day in (series[0][0], series[-1][0])]
        if not days:
            return []
        sessions = closed_sessions(self._now)
        return sessions[bisect_left(sessions, min(days)) : bisect_right(sessions, max(days))]

    def _curve(
        self,
        book: _Book,
        history: PortfolioHistory,
        sessions: list[date],
        start: date | None,
        ibov: Prices | None = None,
    ) -> _Curve | None:
        """Portfolio, CDI and Ibovespa from the same day; ``None`` before the first close."""
        first_day = history.first_day
        if first_day is None:
            return None
        begin = max(first_day, start or first_day)
        position = bisect_left(sessions, begin)
        if position == len(sessions):
            return None
        bought_on_first_session = any(
            t.kind is TransactionKind.BUY and t.trade_date <= sessions[position]
            for t in book.transactions
            if t.asset_id
        )
        # O ponto zero é o fechamento anterior. Posição informada, sem compra, começa a
        # contar do fechamento do próprio dia: antes dele não se sabe de nada.
        if position and (begin > first_day or bought_on_first_session):
            position -= 1
        sessions = sessions[position:]
        cdi = self._benchmark(Benchmark.CDI, sessions[0])
        if ibov is None:
            ibov = self._benchmark(Benchmark.IBOV, sessions[0] - _PRICE_LOOKBACK)
        return _Curve(
            sessions=sessions,
            portfolio=accumulate(day.change for day in history.results(sessions)),
            cdi=cdi_accumulated(cdi, sessions),
            ibov=index_accumulated(ibov, sessions),
        )

    def _benchmark(self, code: Benchmark, start: date) -> Prices:
        rows = self._benchmarks.history(code, start)
        return [(date.fromisoformat(row["date"]), row["value"]) for row in rows]

    def _income(self, book: _Book) -> tuple[list[Income], bool]:
        """Payouts of the portfolio and whether the announcements could be read."""
        payouts, available = {}, False
        if self._payouts is not None:
            try:
                payouts, available = self._payouts.list_for(list(book.assets.values())), True
            except APIError as error:
                if not is_missing_table(error):
                    raise
        periods = [
            (date.fromisoformat(start), date.fromisoformat(end))
            for batch in book.imports
            for start, end in batch["periods"]
        ]
        return build_income(book.transactions, book.assets, payouts, periods), available

    def _sales_months(self, book: _Book) -> list[SalesMonth]:
        return sales_by_month(book.transactions, book.assets, self._today)

    def _period_start(self, period: out.Period) -> date | None:
        if period == "ytd":
            return self._today.replace(month=1, day=1)
        if period == "all":
            return None
        months = 6 if period == "6m" else 12
        return (pd.Timestamp(self._today) - pd.DateOffset(months=months)).date()

    def _find_differences(self, book: _Book) -> tuple[list[Difference], date | None]:
        informed = [batch for batch in book.imports if batch["snapshot_date"]]
        if not informed:
            return [], None
        latest = max(informed, key=lambda b: (b["snapshot_date"], b["created_at"]))
        day = date.fromisoformat(latest["snapshot_date"])
        reported: dict[int, Decimal] = defaultdict(Decimal)
        for row in self._portfolios.holdings(latest["id"]):
            # Ativo que saiu da carteira por exclusão manual não volta como diferença.
            if row["asset_id"] in book.assets:
                reported[row["asset_id"]] += row["quantity"]
        return find_differences(book.transactions, reported, day), day

    def _differences(self, book: _Book) -> list[out.DifferenceOut]:
        found, day = self._find_differences(book)
        return [
            out.DifferenceOut(
                symbol=book.assets[d.asset_id]["symbol"],
                name=book.assets[d.asset_id]["name"],
                computed_quantity=float(d.computed_quantity),
                reported_quantity=float(d.reported_quantity),
                reported_date=day,
            )
            for d in found
        ]

    def _missing_splits(self, book: _Book) -> list[out.MissingSplitOut]:
        # Na simulada, o próprio job lança o desdobramento.
        if self._splits is None or book.is_simulated:
            return []
        try:
            splits = self._splits.list_for(book.assets.keys())
        except APIError as error:
            if not is_missing_table(error):
                raise
            return []
        return [
            out.MissingSplitOut(
                symbol=book.assets[missing.asset_id]["symbol"],
                name=book.assets[missing.asset_id]["name"],
                kind=missing.split.kind,
                ex_date=missing.split.ex_date,
                ratio=missing.split.ratio,
                quantity_before=missing.quantity_before,
                quantity_after=missing.quantity_after,
                entry_quantity=missing.entry_quantity,
            )
            for missing in find_missing_splits(book.transactions, splits, self._today)
        ]

    def _unrecognized(self, book: _Book) -> list[out.UnrecognizedOut]:
        pending = [t for t in book.transactions if t.asset_id is None]
        if not pending:
            return []
        targets = {RENAMED[t.source_symbol] for t in pending if t.source_symbol in RENAMED}
        rows = self._assets.find_by_symbols(Market.B3, targets)
        return unrecognized_rows(describe_unknown(pending, {r["symbol"]: r["id"] for r in rows}))


def _same_entry(
    entry: Transaction, transactions: list[Transaction], has_day: bool
) -> Transaction | None:
    """The entry already stored with this key, if the request is really the same.

    ``has_day``: the person chose the date. Without it the day is the one of the sending,
    which may be another when the same entry is sent again.
    """
    if entry.idempotency_key is None:
        return None
    stored = next((t for t in transactions if t.idempotency_key == entry.idempotency_key), None)
    if stored is None:
        return None
    names = ["asset_id", "kind", "quantity", "price", "costs", *["trade_date"] * has_day]
    if any(getattr(stored, name) != getattr(entry, name) for name in names):
        raise PortfolioError(
            "Esta confirmação já foi usada em outro lançamento. Revise e envie de novo."
        )
    return stored


def unrecognized_rows(unknown: list) -> list[out.UnrecognizedOut]:
    return [
        out.UnrecognizedOut(
            source_symbol=u.source_symbol,
            quantity=float(u.quantity),
            first_date=u.first_date,
            suggested_symbol=u.suggested_symbol,
        )
        for u in unknown
    ]


def _history(book: _Book, prices: dict[int, Prices], income: list[Income]) -> PortfolioHistory:
    return PortfolioHistory(
        book.transactions, prices, [(i.accrual_date, float(i.known_amount)) for i in income]
    )


def _last_transaction_date(book: _Book) -> date | None:
    """The Posição of B3 does not count when the other transactions already explain it."""
    applied = {step.transaction.id for step in walk(book.transactions)}
    return max(
        (
            t.trade_date
            for t in book.transactions
            if t.source is not TransactionSource.POSITION or t.id in applied
        ),
        default=None,
    )


def _only_closes(bars: Bars) -> dict[int, Prices]:
    return {i: [(day, close) for day, close, _ in rows] for i, rows in bars.items()}


def _held(book: _Book) -> dict[int, Position]:
    return {i: p for i, p in positions_at(book.transactions).items() if p.quantity}


def _value(position: Position, prices: Prices) -> float:
    return float(position.quantity) * prices[-1][1]


def _position_row(
    asset: dict,
    position: Position,
    prices: Prices,
    price_at: datetime | None,
    previous_session: date | None,
    contribution: float | None,
    total: float,
) -> out.PositionOut:
    value = _value(position, prices) if prices else None
    cost = None if position.cost is None else float(position.cost)
    result = None if value is None or cost is None else value - cost
    before = [close for day, close in prices if previous_session and day <= previous_session]
    average = position.average_price
    return out.PositionOut(
        market=asset["market"],
        symbol=asset["symbol"],
        name=asset["name"],
        asset_class=asset["asset_class"],
        quantity=float(position.quantity),
        average_price=None if average is None else round(float(average), 4),
        invested=_money(cost),
        price=prices[-1][1] if prices else None,
        price_date=prices[-1][0] if prices else None,
        price_at=price_at,
        value=_money(value),
        weight_pct=_percent(value / total) if value and total else None,
        day_change_pct=_percent(prices[-1][1] / before[-1] - 1) if before else None,
        day_contribution=_money(contribution),
        result=_money(result),
        result_pct=_percent(result / cost) if result is not None and cost else None,
        has_missing_history=position.has_missing_history,
    )


def _transaction_row(transaction: Transaction, assets: dict[int, dict]) -> out.TransactionOut:
    asset = assets.get(transaction.asset_id, {})
    return out.TransactionOut(
        id=transaction.id,
        market=asset.get("market"),
        symbol=asset.get("symbol"),
        name=asset.get("name"),
        source_symbol=transaction.source_symbol,
        kind=transaction.kind,
        trade_date=transaction.trade_date,
        quantity=transaction.quantity,
        price=transaction.price,
        costs=transaction.costs,
        amount=transaction.amount,
        source=transaction.source,
    )


def _year(month: SalesMonth) -> int:
    return int(month.month[:4])


def _has_sales(month: SalesMonth) -> bool:
    return any(g.sales_count for g in month.groups.values()) or bool(month.not_calculated)


def _sales_month_row(month: SalesMonth, assets: dict[int, dict]) -> out.SalesMonthOut:
    return out.SalesMonthOut(
        month=month.month,
        is_closed=month.is_closed,
        stock_sales=month.stock_sales,
        stock_sales_count=month.stock_sales_count,
        stock_calculated_count=month.stock_calculated_count,
        stock_result=month.stock_result,
        is_within_limit=month.is_within_limit,
        gain_within_limit=month.gain_within_limit,
        groups=[
            out.SalesGroupOut(
                group=name,
                sales=group.sales,
                sales_count=group.sales_count,
                calculated_count=group.calculated_count,
                result=group.result,
                losses_used=group.losses_used,
                gain_after_losses=group.gain_after_losses,
                loss_balance=group.loss_balance,
            )
            for name, group in month.groups.items()
        ],
        payment_deadline=month.payment_deadline,
        not_calculated=[
            out.SaleNotCalculatedOut(
                symbol=sale.transaction.source_symbol
                if sale.left_out is LeftOut.UNKNOWN_ASSET
                else assets[sale.transaction.asset_id]["symbol"],
                trade_date=sale.transaction.trade_date,
                amount=sale.amount,
                reason=sale.left_out,
            )
            for sale in month.not_calculated
        ],
        warnings=sorted(month.warnings),
        is_complete=month.is_complete,
    )


def _income_row(income: Income, assets: dict[int, dict]) -> out.IncomeOut:
    asset = assets[income.asset_id]
    return out.IncomeOut(
        symbol=asset["symbol"],
        name=asset["name"],
        kind=income.kind,
        status=income.status,
        quantity=income.quantity,
        gross_amount=income.gross_amount,
        net_amount=income.net_amount,
        tax_status=income.tax_status,
        record_date=income.record_date,
        payment_date=income.payment_date,
    )


def _total(entries) -> dict:
    entries = list(entries)
    return {
        "amount": sum((i.known_amount for i in entries), Decimal(0)),
        "has_unknown_tax": any(i.net_amount is None for i in entries),
    }


def _weight_rows(weights: dict[tuple, float]) -> list[out.WeightOut]:
    return [
        out.WeightOut(sector=sector, asset_class=asset_class, weight_pct=_percent(weight))
        for (sector, asset_class), weight in sorted(weights.items(), key=lambda item: -item[1])
    ]


def _day_percent(change: float | None, total: float) -> float | None:
    """Change over what the portfolio was worth before it, deposits of the day included."""
    if change is None or total - change <= 0:
        return None
    return _percent(change / (total - change))


def _money(value: float | Decimal | None) -> float | None:
    return None if value is None else round(float(value), 2)


def _percent(fraction: float | None) -> float | None:
    return None if fraction is None else round(100 * fraction, 2)


def _units(quantity: Decimal) -> str:
    return f"{quantity.normalize():f}".replace(".", ",")
