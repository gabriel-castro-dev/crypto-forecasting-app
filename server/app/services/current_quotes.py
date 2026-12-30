"""Current price of B3 assets for the screens, or the last close when there is none."""

import math
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone

from app.market_data.models import LiveQuote, Market
from app.repositories.assets_repository import AssetsRepository
from app.schemas.quotes import QuoteOut, QuotesOut
from app.services.live_quotes import LiveQuotes
from app.services.quotes import Quote, Quotes

_BRASILIA = timezone(timedelta(hours=-3))


class CurrentQuotes:
    """Most calls are answered from memory, so the database is opened only when needed.

    Args:
        open_database: Gives the repositories that act as the signed-in person.
    """

    def __init__(
        self,
        live: LiveQuotes,
        open_database: Callable[[], tuple[AssetsRepository, Quotes]],
        now: datetime | None = None,
    ):
        self._live = live
        self._open_database = open_database
        self._now = now or datetime.now(timezone.utc)

    def get(self, symbols: list[str]) -> QuotesOut:
        """Quotes in the order asked; repeated and unknown symbols are left out."""
        symbols = list(dict.fromkeys(symbols))
        database, assets = None, {}
        # Só ativo cadastrado chega à fonte externa. Quem já foi lido já passou por aqui.
        if new := [s for s in symbols if not self._live.has_read(s)]:
            database = self._open_database()
            assets = _by_symbol(database[0], new)
            symbols = [s for s in symbols if s not in new or s in assets]
        live = self._live.get(symbols)
        closes: dict[str, Quote] = {}
        if missing := [s for s in symbols if s not in live]:
            repository, stored = database or self._open_database()
            if unread := [s for s in missing if s not in assets]:
                assets |= _by_symbol(repository, unread)
            closes = stored.last(Market.B3, [assets[s] for s in missing if s in assets])
        return QuotesOut(
            market_open=self._live.is_open(),
            delay_minutes=int(self._live.delay.total_seconds() // 60),
            refresh_in_seconds=math.ceil(self._live.next_refresh().total_seconds()),
            quotes=[
                self._delayed(symbol, live[symbol])
                if symbol in live
                else _close(symbol, closes[symbol])
                for symbol in symbols
                if symbol in live or symbol in closes
            ],
        )

    def _delayed(self, symbol: str, quote: LiveQuote) -> QuoteOut:
        day = trade_day(quote)
        # Antes do primeiro negócio do dia, a fonte já zerou a variação: 0,00% seria falso.
        traded_today = day == self._now.astimezone(_BRASILIA).date()
        previous = quote.previous_close if traded_today else None
        return QuoteOut(
            symbol=symbol,
            kind="delayed",
            price=float(quote.price),
            previous_close=None if previous is None else float(previous),
            change_pct=None
            if previous is None
            else round(100 * float(quote.price / previous - 1), 2),
            trade_date=day,
            traded_at=quote.at,
            source=self._live.source,
        )


def trade_day(quote: LiveQuote) -> date:
    """B3 session in which the trade happened."""
    return quote.at.astimezone(_BRASILIA).date()


def _close(symbol: str, quote: Quote) -> QuoteOut:
    return QuoteOut(
        symbol=symbol,
        kind="close",
        price=float(quote.price),
        trade_date=quote.date,
        source="stored",
    )


def _by_symbol(repository: AssetsRepository, symbols: list[str]) -> dict[str, dict]:
    return {row["symbol"]: row for row in repository.find_by_symbols(Market.B3, symbols)}
