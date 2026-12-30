"""Price of B3 assets for the screens: the one of the moment or the last close."""

import math
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone

from app.market_data.calendar import is_session_open
from app.market_data.models import LiveQuote, Market
from app.repositories.assets_repository import AssetsRepository
from app.schemas.quotes import QuoteOut, QuotesOut
from app.services.live_quotes import LiveQuotes
from app.services.previous_closes import PreviousCloses
from app.services.quotes import Quote, Quotes, close_quote

_BRASILIA = timezone(timedelta(hours=-3))


class CurrentQuotes:
    """Most calls about the moment are answered from memory, so the database is opened only
    when needed.

    Args:
        live: Prices of the day; ``None`` when they are turned off, and then only closes of
            earlier days are told.
        open_database: Gives the repositories that act as the signed-in person.
    """

    def __init__(
        self,
        live: LiveQuotes | None,
        previous: PreviousCloses,
        open_database: Callable[[], tuple[AssetsRepository, Quotes]],
        now: datetime | None = None,
    ):
        self._live = live
        self._previous = previous
        self._open_database = open_database
        self._now = now or datetime.now(timezone.utc)
        self._today = self._now.astimezone(_BRASILIA).date()

    def get(self, symbols: list[str]) -> QuotesOut:
        """Quotes in the order asked; repeated and unknown symbols are left out."""
        symbols = list(dict.fromkeys(symbols))
        quotes = {} if self._live is None else self._moment(symbols)
        if missing := [s for s in symbols if s not in quotes]:
            quotes |= self._closes(missing)
        source = self._live or self._previous
        return QuotesOut(
            market_open=is_session_open(self._now),
            delay_minutes=int(self._live.delay.total_seconds() // 60) if self._live else None,
            refresh_in_seconds=math.ceil(source.next_refresh().total_seconds()),
            quotes=[quotes[symbol] for symbol in symbols if symbol in quotes],
        )

    def _moment(self, symbols: list[str]) -> dict[str, QuoteOut]:
        # Só ativo cadastrado chega à fonte externa. Quem já foi lido já passou por aqui.
        if new := [s for s in symbols if not self._live.has_read(s)]:
            known = _by_symbol(self._open_database()[0], new)
            symbols = [s for s in symbols if s not in new or s in known]
        return {s: self._delayed(s, quote) for s, quote in self._live.get(symbols).items()}

    def _closes(self, symbols: list[str]) -> dict[str, QuoteOut]:
        """Stored closes; an asset that has none yet is read from the source."""
        repository, stored = self._open_database()
        assets = _by_symbol(repository, symbols)
        before = None if self._live else self._today
        closes = stored.last(Market.B3, assets.values(), before)
        quotes = {s: _close(s, quote, "stored") for s, quote in closes.items()}
        found = self._previous.get([s for s in assets if s not in quotes])
        return quotes | {
            s: _close(s, close_quote(*rows[-1]), self._previous.source) for s, rows in found.items()
        }

    def _delayed(self, symbol: str, quote: LiveQuote) -> QuoteOut:
        day = trade_day(quote)
        # Antes do primeiro negócio do dia, a fonte já zerou a variação: 0,00% seria falso.
        previous = quote.previous_close if day == self._today else None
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


def _close(symbol: str, quote: Quote, source: str) -> QuoteOut:
    return QuoteOut(
        symbol=symbol,
        kind="close",
        price=float(quote.price),
        trade_date=quote.date,
        source=source,
    )


def _by_symbol(repository: AssetsRepository, symbols: list[str]) -> dict[str, dict]:
    return {row["symbol"]: row for row in repository.find_by_symbols(Market.B3, symbols)}
