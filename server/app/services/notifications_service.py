"""Notices of the bell: few, useful and without alarm.

They are worked out when asked, from what is already stored. Only what the person read is
kept. The rules and where they come from are in
``docs/fases/2026-12-30-patrimonio-e-avisos.md``.
"""

import math
from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256

from postgrest.exceptions import APIError

from app.market_data.models import Market
from app.news.highlights import STORY_LENGTH, Story, Topic, main_stories
from app.news.models import FilingType
from app.news.sources import source_name
from app.orders.models import Side
from app.portfolio.off_exchange import OffExchangeClass, OffExchangePosition
from app.repositories.errors import is_missing_table
from app.repositories.news_repository import NewsRepository
from app.repositories.notifications_repository import NotificationsRepository
from app.repositories.orders_repository import OrdersRepository
from app.schemas.asset_forecast import SignalKind, SignalOut
from app.schemas.notifications import (
    MoneyPart,
    NoticeKind,
    NoticeOut,
    NoticeTargetOut,
    NotificationsOut,
    UnitsPart,
)
from app.services.asset_forecasts import AssetForecasts
from app.services.portfolio_service import PortfolioReview, PortfolioService
from app.services.wealth_reading import OffExchangeBooks
from app.services.wealth_service import paper_ending

_BRASILIA = timezone(timedelta(hours=-3))
_RECENT = timedelta(days=14)
_NEWS_RECENT = timedelta(days=3)
# Perto de quatro dias de manchetes da B3, das mais novas para as mais velhas. O PostgREST
# devolve no máximo 1.000.
_MAX_HEADLINES = 1000
_MATURITY_AHEAD = timedelta(days=30)
_MATURITY_NEAR = timedelta(days=7)
# O que não pede resposta: até 5 por dia. No total, a lista cabe em uma rolagem.
_MAX_PER_DAY = 5
_MAX_ITEMS = 20
_RULE_CHANGE = "rule_change:"

_IMPORTANCE = {"high": 0, "medium": 1, "low": 2}
_PAYOUTS = {"dividend": "dividendos", "jcp": "JCP", "fii_income": "rendimento"}
_TOPICS = {
    Topic.TAX: ("Imposto", "Fala de imposto sobre investimentos."),
    Topic.RATES: ("Juros", "Os juros mudam quanto rendem a renda fixa e os fundos."),
    Topic.INFLATION: ("Inflação", "A inflação pesa nos juros e no que o dinheiro compra."),
    Topic.EXCHANGE: ("Bolsa", "Fala da bolsa como um todo, onde estão ações, ETFs e FIIs."),
    Topic.OIL: ("Petróleo", "Costuma mexer com combustíveis, inflação e bolsa."),
    Topic.WAR: ("Guerra", "Conflitos costumam mexer com dólar, petróleo e bolsa."),
}
# Ordem de "Para ver agora": o que pede resposta, o que tem data, o que falta informar.
_SEE_NOW = {
    NoticeKind.ORDER_ANSWER: 0,
    NoticeKind.QUANTITY_DIFFERENCE: 1,
    NoticeKind.MATURITY: 2,
    NoticeKind.MISSING_RATE: 3,
}
_MAX_SEE_NOW = 3
_SESSIONS_PER_YEAR = 252
_HORIZONS = {5: "1 semana", 21: "1 mês", 63: "3 meses"}


@dataclass(frozen=True, slots=True, kw_only=True)
class _Notice:
    """``subject`` tells one notice from another: when it changes, it is unread again.
    ``weight`` breaks the tie between notices of the same day. ``label`` goes in the colored
    square; ``event_date`` is when the thing happens, and ``date`` when it became known."""

    kind: NoticeKind
    importance: str
    date: date
    title: str
    detail: list
    target: NoticeTargetOut
    subject: tuple
    label: str
    asset_class: str | None = None
    symbol: str | None = None
    event_date: date | None = None
    source_name: str | None = None
    is_warning: bool = False
    weight: float = 0.0

    @property
    def key(self) -> str:
        # Resumo do assunto: a tabela de leituras não conta quais ativos a pessoa tem.
        text = "|".join(map(str, self.subject))
        return f"{self.kind}:{sha256(text.encode()).hexdigest()[:24]}"


@dataclass(slots=True)
class _Holdings:
    """What the person holds on the exchange, all real portfolios together."""

    symbols: dict[int, str] = field(default_factory=dict)
    classes: dict[int, str] = field(default_factory=dict)
    since: dict[int, date] = field(default_factory=dict)
    costs: dict[int, Decimal] = field(default_factory=lambda: defaultdict(Decimal))

    def add(self, review: PortfolioReview) -> None:
        for asset_id, position in review.held.items():
            self.symbols[asset_id] = review.assets[asset_id]["symbol"]
            self.classes[asset_id] = review.assets[asset_id]["asset_class"]
            day = review.held_since[asset_id]
            self.since[asset_id] = min(day, self.since.get(asset_id, day))
            self.costs[asset_id] += position.cost or 0

    def square(self, asset_id: int) -> dict:
        """Fields of a notice about one asset."""
        symbol = self.symbols[asset_id]
        return {"label": symbol, "symbol": symbol, "asset_class": self.classes[asset_id]}

    def weight(self, asset_id: int) -> float:
        """Part of what was paid for everything held on the exchange."""
        whole = sum(self.costs.values())
        return float(self.costs[asset_id] / whole) if whole else 0.0

    def share(self, asset_id: int) -> str:
        percent = round(100 * self.weight(asset_id))
        symbol = self.symbols[asset_id]
        if not percent:
            return f"Você tem {symbol} na carteira"
        return f"{symbol} é {percent}% do que você aplicou na bolsa"


class NotificationsService:
    def __init__(
        self,
        reads: NotificationsRepository,
        portfolios: PortfolioService,
        orders: OrdersRepository,
        news: NewsRepository,
        forecasts: AssetForecasts,
        books: OffExchangeBooks,
        now: datetime | None = None,
    ):
        self._reads = reads
        self._portfolios = portfolios
        self._orders = orders
        self._news = news
        self._forecasts = forecasts
        self._books = books
        self._now = now or datetime.now(timezone.utc)
        self._today = self._now.astimezone(_BRASILIA).date()
        self._start = self._today - _RECENT

    def current(self) -> NotificationsOut:
        """What matters now, the most important first."""
        read = self._reads.read_keys()
        reviews = self._portfolios.review_real()
        holdings = _Holdings()
        for review in reviews.values():
            holdings.add(review)
        found = [
            *_unless_missing(self._order_notices),
            *_difference_notices(reviews),
            *(n for each in reviews.items() for n in self._payout_notices(*each, holdings)),
            *self._paper_notices(reviews),
            *_unless_missing(lambda: self._fact_notices(holdings)),
            *_unless_missing(lambda: self._news_notices(holdings, has_portfolio=bool(reviews))),
            *_unless_missing(lambda: self._signal_notices(holdings)),
        ]
        see_now = _see_now(found, read)
        shown = _limited(found, see_now)
        items = [_row(notice, notice.key in read) for notice in shown]
        return NotificationsOut(
            items=items,
            see_now=see_now,
            unread_count=sum(not item.is_read for item in items),
            omitted_count=len(found) - len(shown),
            read_rule_changes=sorted(key for key in read if key.startswith(_RULE_CHANGE)),
        )

    def mark_read(self, keys: Collection[str]) -> None:
        self._reads.mark_read(keys)

    # Um método por assunto

    def _order_notices(self) -> Iterable[_Notice]:
        """One notice, whatever the number of orders. An order of today is still being
        carried out: it asks nothing yet."""
        waiting = [
            order
            for order in self._orders.awaiting_answer()
            if self._day_of(order["confirmed_at"]) < self._today
        ]
        if not waiting:
            return
        one = waiting[0] if len(waiting) == 1 else None
        yield _Notice(
            kind=NoticeKind.ORDER_ANSWER,
            importance="high",
            date=self._day_of(waiting[-1]["confirmed_at"]),
            title=f"Você executou a ordem de {one['asset']['symbol']}?"
            if one
            else f"{len(waiting)} ordens esperam sua resposta",
            detail=[
                *(self._describe_order(one) if one else []),
                "Sua carteira só muda depois que você responder.",
            ],
            target=NoticeTargetOut(
                screen="order" if one else "orders",
                order_id=one and one["id"],
                portfolio_id=_only({order["portfolio_id"] for order in waiting}),
            ),
            subject=tuple(order["id"] for order in waiting),
            label=_only({order["asset"]["symbol"] for order in waiting}) or "Ordens",
            symbol=_only({order["asset"]["symbol"] for order in waiting}),
            asset_class=_only({order["asset"]["asset_class"] for order in waiting}),
        )

    def _describe_order(self, order: dict) -> list:
        is_buy, limit = order["side"] == Side.BUY, order["limit_price"]
        price = f" {'por até' if is_buy else 'a partir de'} {_price(float(limit))}" if limit else ""
        return [
            "Compra de " if is_buy else "Venda de ",
            UnitsPart(units=float(order["quantity"])),
            f" {order['asset']['symbol']}{price}, preparada em "
            f"{self._day_of(order['confirmed_at']):%d/%m}. ",
        ]

    def _payout_notices(
        self, portfolio_id: str, review: PortfolioReview, holdings: _Holdings
    ) -> Iterable[_Notice]:
        """One notice by asset, day of payment and state: JCP and dividend come together."""
        groups = defaultdict(list)
        for entry in review.income:
            is_paid = entry.status == "paid"
            if is_paid:
                day = entry.payment_date
            else:
                day = entry.announced_on or min(entry.record_date, self._today)
            if self._start <= day <= self._today:
                groups[entry.asset_id, entry.payment_date, is_paid].append((day, entry))
        for (asset_id, payment, is_paid), rows in groups.items():
            entries = [entry for _, entry in rows]
            symbol = review.assets[asset_id]["symbol"]
            amount = float(sum(entry.known_amount for entry in entries))
            names = {_PAYOUTS.get(entry.kind, "provento") for entry in entries}
            name = names.pop() if len(names) == 1 else "proventos"
            before_tax = " antes do imposto" if any(e.net_amount is None for e in entries) else ""
            after_tax = ", já sem o imposto" if any(e.kind == "jcp" for e in entries) else ""
            after_tax = "" if before_tax else after_tax
            if is_paid:
                known = all(entry.tax_status == "reported" for entry in entries)
                start = "Você recebeu " if known else "Você deve ter recebido "
                detail = [
                    start,
                    MoneyPart(money=amount),
                    f"{before_tax}, em {payment:%d/%m}{after_tax}.",
                ]
            else:
                when = f" em {payment:%d/%m}" if payment else ", ainda sem data de pagamento"
                detail = [
                    "Você deve receber ",
                    MoneyPart(money=amount),
                    f"{before_tax}{when}{after_tax}.",
                ]
            yield _Notice(
                kind=NoticeKind.PAYOUT_PAID if is_paid else NoticeKind.PAYOUT_ANNOUNCED,
                importance="medium",
                date=max(day for day, _ in rows),
                title=f"{symbol} {'pagou' if is_paid else 'anunciou'} {name}",
                detail=detail,
                target=NoticeTargetOut(screen="payouts", portfolio_id=portfolio_id),
                label=symbol,
                symbol=symbol,
                asset_class=review.assets[asset_id]["asset_class"],
                event_date=payment,
                subject=(
                    portfolio_id,
                    asset_id,
                    payment,
                    *sorted(str(e.record_date) for e in entries),
                ),
                weight=holdings.weight(asset_id) if asset_id in holdings.symbols else 0.0,
            )

    def _paper_notices(self, reviews: Collection[str]) -> Iterable[_Notice]:
        """The end of each paper, told a month and a week before, and the rates to inform."""
        open_book = self._books.get(OffExchangeClass.FIXED_INCOME)
        if open_book is None:
            return
        latest = self._today + _MATURITY_AHEAD
        without_rate = []
        for portfolio_id in reviews:
            for paper in _unless_missing(lambda: open_book(portfolio_id).positions(self._today)):
                if paper.maturity and self._today <= paper.maturity <= latest:
                    yield self._maturity_notice(portfolio_id, paper)
                if paper.needs_rate and (not paper.maturity or paper.maturity > self._today):
                    without_rate.append((portfolio_id, paper))
        if without_rate:
            yield _missing_rate_notice(without_rate)

    def _maturity_notice(self, portfolio_id: str, paper: OffExchangePosition) -> _Notice:
        days = (paper.maturity - self._today).days
        when = {0: "hoje", 1: "amanhã"}.get(days, f"em {days} dias")
        ending = paper_ending(paper)
        amount = MoneyPart(money=ending.amount)
        if ending.basis == "current_value":
            detail = ["Vale ", amount, " hoje. Ainda não dá para estimar o valor no fim."]
        else:
            tax = {
                "exempt": "sem imposto de renda",
                "deducted": "já sem o imposto",
                "unknown": "antes do imposto",
            }[ending.tax]
            detail = ["Cerca de ", amount, f" voltam para a sua conta, {tax}."]
        is_near = paper.maturity - self._today <= _MATURITY_NEAR
        ahead = _MATURITY_NEAR if is_near else _MATURITY_AHEAD
        return _Notice(
            kind=NoticeKind.MATURITY,
            importance="high" if is_near else "medium",
            date=paper.maturity - ahead,
            title=f"{paper.name} vence {when}",
            detail=detail,
            target=NoticeTargetOut(
                screen="fixed_income", symbol=paper.key, portfolio_id=portfolio_id
            ),
            label=f"{paper.maturity:%d/%m}",
            asset_class=OffExchangeClass.FIXED_INCOME,
            event_date=paper.maturity,
            subject=(portfolio_id, paper.key, paper.maturity, ahead.days),
            weight=1.0,
        )

    def _fact_notices(self, holdings: _Holdings) -> Iterable[_Notice]:
        """One notice by company, whatever the number of material facts."""
        ids = {symbol: asset_id for asset_id, symbol in holdings.symbols.items()}
        start = datetime.combine(self._start, datetime.min.time(), _BRASILIA)
        rows = self._news.published_between(Market.B3, ids, start, self._now)
        companies = defaultdict(list)
        for row in rows:
            symbols = tuple(sorted(row["symbols"] & ids.keys()))
            if row["filing_type"] != FilingType.MATERIAL_FACT or not symbols:
                continue
            if self._day_of(row["published_at"]) >= min(holdings.since[ids[s]] for s in symbols):
                companies[symbols].append(row)
        for symbols, facts in companies.items():
            heaviest = max(symbols, key=lambda symbol: holdings.weight(ids[symbol]))
            names, many = " e ".join(symbols), len(symbols) > 1
            what = "um fato relevante" if len(facts) == 1 else f"{len(facts)} fatos relevantes"
            yield _Notice(
                kind=NoticeKind.MATERIAL_FACT,
                importance="medium",
                date=self._day_of(facts[-1]["published_at"]),
                title=f"{names} {'publicaram' if many else 'publicou'} {what}",
                detail=[f"{holdings.share(ids[heaviest])}; o documento oficial conta o que muda."],
                target=NoticeTargetOut(screen="asset_news", symbol=heaviest),
                subject=tuple(row["id"] for row in facts),
                **holdings.square(ids[heaviest]),
                weight=holdings.weight(ids[heaviest]),
            )

    def _news_notices(self, holdings: _Holdings, has_portfolio: bool) -> Iterable[_Notice]:
        """Few headlines, chosen by ``main_stories``. Rates, inflation and taxes reach also who
        has only fixed income and funds."""
        if not has_portfolio:
            return
        ids = {symbol: asset_id for asset_id, symbol in holdings.symbols.items()}
        start = self._today - _NEWS_RECENT
        first = datetime.combine(start, datetime.min.time(), _BRASILIA) - STORY_LENGTH
        rows = self._news.recent_headlines(Market.B3, first, _MAX_HEADLINES)
        weights = {symbol: holdings.weight(asset_id) for symbol, asset_id in ids.items()}
        since = {symbol: holdings.since[asset_id] for symbol, asset_id in ids.items()}
        topics = set(Topic) if ids else {Topic.TAX, Topic.RATES, Topic.INFLATION}
        for story in main_stories(rows, weights, since, topics, start):
            yield _news_notice(story, ids, holdings)

    def _signal_notices(self, holdings: _Holdings) -> Iterable[_Notice]:
        changes = self._forecasts.changes_since(list(holdings.symbols), self._start, self._today)
        for asset_id, signals in changes.items():
            for signal in signals:
                if signal.date >= holdings.since[asset_id]:
                    yield _signal_notice(signal, asset_id, holdings)

    def _day_of(self, instant: str) -> date:
        return datetime.fromisoformat(instant).astimezone(_BRASILIA).date()


def _news_notice(story: Story, ids: Mapping[str, int], holdings: _Holdings) -> _Notice:
    first = story.rows[0]
    if story.symbol:
        square = holdings.square(ids[story.symbol])
        about = f"{holdings.share(ids[story.symbol])}."
    else:
        label, about = _TOPICS[story.topic]
        square = {"label": label}
    name = source_name(first["source"])
    others = sorted({source_name(row["source"]) for row in story.rows} - {name})
    also = f" Também saiu em {_joined(others)}." if others else ""
    return _Notice(
        kind=NoticeKind.NEWS,
        importance="low",
        date=story.day,
        title=first["title"],
        detail=[about + also],
        target=NoticeTargetOut(screen="external", url=first["url"], symbol=story.symbol),
        source_name=name,
        subject=(first["id"],),
        weight=story.weight,
        **square,
    )


def _missing_rate_notice(papers: Sequence[tuple[str, OffExchangePosition]]) -> _Notice:
    names = [paper.name for _, paper in papers]
    if len(names) == 1:
        title, who = f"Falta a taxa de {names[0]}", "Ele conta"
    else:
        shown = names if len(names) <= 3 else [*names[:2], f"mais {len(names) - 2}"]
        title, who = f"Falta a taxa de {len(names)} papéis", f"{_joined(shown)} contam"
    return _Notice(
        kind=NoticeKind.MISSING_RATE,
        importance="medium",
        date=max(paper.value_date for _, paper in papers),
        title=title,
        detail=[f"{who} pelo valor aplicado até você informar."],
        target=NoticeTargetOut(
            screen="fixed_income", portfolio_id=_only({portfolio for portfolio, _ in papers})
        ),
        label="Taxa",
        asset_class=OffExchangeClass.FIXED_INCOME,
        subject=tuple(sorted((portfolio, paper.key) for portfolio, paper in papers)),
    )


def _difference_notices(reviews: Mapping[str, PortfolioReview]) -> Iterable[_Notice]:
    differences = [d for review in reviews.values() for d in review.differences]
    if not differences:
        return
    first = differences[0]
    classes = {
        asset["symbol"]: asset["asset_class"]
        for review in reviews.values()
        for asset in review.assets.values()
    }
    symbol = _only({d.symbol for d in differences})
    if len(differences) == 1:
        title = f"A quantidade de {first.symbol} não bate"
        detail = [
            "Sua carteira soma ",
            UnitsPart(units=first.computed_quantity),
            " e a B3 informou ",
            UnitsPart(units=first.reported_quantity),
            f" em {first.reported_date:%d/%m}.",
        ]
    else:
        title = f"{len(differences)} ativos com quantidade que não bate"
        detail = ["O total da carteira pode estar errado até você conferir."]
    yield _Notice(
        kind=NoticeKind.QUANTITY_DIFFERENCE,
        importance="high",
        date=max(d.reported_date for d in differences),
        title=title,
        detail=detail,
        target=NoticeTargetOut(
            screen="differences",
            portfolio_id=_only({i for i, review in reviews.items() if review.differences}),
        ),
        label=symbol or f"{len(differences)} ativos",
        symbol=symbol,
        asset_class=_only({classes[d.symbol] for d in differences}),
        subject=tuple(
            sorted(
                (d.symbol, d.computed_quantity, d.reported_quantity, str(d.reported_date))
                for d in differences
            )
        ),
    )


def _signal_notice(signal: SignalOut, asset_id: int, holdings: _Holdings) -> _Notice:
    symbol, share = holdings.symbols[asset_id], holdings.share(asset_id)
    if signal.kind in (SignalKind.ABOVE_RANGE, SignalKind.BELOW_RANGE):
        above = signal.kind is SignalKind.ABOVE_RANGE
        side, limit = ("acima", "upper") if above else ("abaixo", "lower")
        name = "histórica" if signal.is_fallback else "provável"
        values = signal.reason_values
        kind = NoticeKind.OUT_OF_RANGE
        title = f"{symbol} ficou {side} da faixa {name}"
        effect = (
            f"fechou em {_price(values['price'])}, e a faixa de "
            f"{_HORIZONS[signal.horizon_sessions]} ia {'até' if above else 'a partir de'} "
            f"{_price(values[limit])}"
        )
    else:
        up = signal.kind is SignalKind.RISK_UP
        kind = NoticeKind.RISK_CHANGE
        title = f"{symbol} está oscilando {'mais' if up else 'menos'} que o normal"
        now, usual = (
            f"{signal.reason_values[name] / math.sqrt(_SESSIONS_PER_YEAR):.1f}%".replace(".", ",")
            for name in ("volatility", "usual_volatility")
        )
        effect = f"o preço varia cerca de {now} por dia, e o costume é {usual}"
    return _Notice(
        kind=kind,
        importance="low",
        date=signal.date,
        title=title,
        detail=[f"{share}; {effect}."],
        target=NoticeTargetOut(screen="asset", symbol=symbol),
        subject=(asset_id, signal.kind, signal.date),
        is_warning=signal.kind is SignalKind.RISK_UP,
        **holdings.square(asset_id),
        weight=holdings.weight(asset_id),
    )


def _see_now(notices: Iterable[_Notice], read: Collection[str]) -> list[str]:
    """Keys of what asks for something or has a day coming, for the home screen.

    What only informs, as one asset swinging more than usual, enters if there is room and
    leaves when it is read.
    """
    asking = sorted(
        (n for n in notices if n.kind in _SEE_NOW),
        key=lambda n: (_SEE_NOW[n.kind], n.event_date or n.date, n.key),
    )
    warnings = sorted(
        (n for n in notices if n.is_warning and n.key not in read), key=lambda n: (-n.weight, n.key)
    )
    return [notice.key for notice in [*asking, *warnings[:1]]][:_MAX_SEE_NOW]


def _limited(notices: Iterable[_Notice], always: Collection[str]) -> list[_Notice]:
    """Sort and keep the first ones; what asks for an answer, and ``always``, stay."""
    by_day: Mapping[date, int] = defaultdict(int)
    kept = []
    for notice in sorted(
        notices, key=lambda n: (_IMPORTANCE[n.importance], -n.date.toordinal(), -n.weight, n.key)
    ):
        if notice.importance != "high" and notice.key not in always:
            by_day[notice.date] += 1
            if by_day[notice.date] > _MAX_PER_DAY or len(kept) >= _MAX_ITEMS:
                continue
        kept.append(notice)
    return kept


def _row(notice: _Notice, is_read: bool) -> NoticeOut:
    return NoticeOut(
        key=notice.key,
        kind=notice.kind,
        importance=notice.importance,
        date=notice.date,
        event_date=notice.event_date,
        asset_class=notice.asset_class,
        symbol=notice.symbol,
        label=notice.label,
        title=notice.title,
        detail=notice.detail,
        source_name=notice.source_name,
        target=notice.target,
        is_read=is_read,
    )


def _only(values: Collection) -> str | None:
    """The single value, or nothing when there are several."""
    return next(iter(values)) if len(values) == 1 else None


def _joined(names: Sequence[str]) -> str:
    return " e ".join(filter(None, [", ".join(names[:-1]), names[-1]]))


def _unless_missing(read: Callable[[], Iterable]) -> list:
    """What ``read`` gives, or nothing while a table it needs does not exist."""
    try:
        return list(read())
    except APIError as error:
        if not is_missing_table(error):
            raise
        return []


def _price(value: float) -> str:
    """R$ 1.234,56"""
    return f"R$ {value:,.2f}".translate(str.maketrans(",.", ".,"))
