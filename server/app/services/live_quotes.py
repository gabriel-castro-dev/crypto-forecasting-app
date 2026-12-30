"""Current prices, read from a public source and kept only in memory (ADR-0015)."""

import logging
from collections.abc import Callable, Collection
from concurrent.futures import Future, wait
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from threading import Lock

from app.market_data.calendar import session_hours, session_open_or_next
from app.market_data.models import LiveQuote
from app.market_data.ports import LiveQuotesProvider

logger = logging.getLogger(__name__)

REFRESH_EVERY = timedelta(seconds=60)
_CLOSED_TTL = timedelta(minutes=30)
# Com a fonte fora do ar, o preço guardado ainda serve por um tempo: a hora dele vai junto.
_USABLE_FOR = timedelta(hours=1)
_PAUSE_AFTER_FAILURE = timedelta(seconds=60)
_WAIT_FOR_OTHERS = timedelta(seconds=8)
# Em 29/12/2026, o preço final de um ETF saiu às 18:19, com o pregão encerrado às 18:00.
_LAST_PRICES = timedelta(minutes=20)


@dataclass(frozen=True, slots=True)
class _Entry:
    """``quote`` is ``None`` for an asset the source does not know."""

    quote: LiveQuote | None
    read_at: datetime
    expires_at: datetime


class LiveQuotes:
    """Quotes shared by everyone in the process; it is safe to call from many threads.

    People asking for the same asset together cause a single call to the source, and a
    failing source is left alone for a minute.
    """

    def __init__(self, provider: LiveQuotesProvider, clock: Callable[[], datetime] | None = None):
        self._provider = provider
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._lock = Lock()
        self._entries: dict[str, _Entry] = {}
        self._pending: dict[str, Future] = {}
        self._paused_until = datetime.min.replace(tzinfo=timezone.utc)

    @property
    def source(self) -> str:
        return self._provider.source

    @property
    def delay(self) -> timedelta:
        return self._provider.delay

    def get(self, symbols: Collection[str]) -> dict[str, LiveQuote]:
        """Quote by symbol. It never raises: what could not be read is left out."""
        now = self._clock()
        done: Future = Future()
        with self._lock:
            old = [s for s in dict.fromkeys(symbols) if not self._is_fresh(s, now)]
            others = {self._pending[s] for s in old if s in self._pending}
            mine = [s for s in old if s not in self._pending and now >= self._paused_until]
            self._pending |= dict.fromkeys(mine, done)
        if mine:
            self._read(mine, done)
        if others:
            wait(others, timeout=_WAIT_FOR_OTHERS.total_seconds())
        with self._lock:
            found = {symbol: self._entries.get(symbol) for symbol in symbols}
        return {
            symbol: entry.quote
            for symbol, entry in found.items()
            if entry and entry.quote and now - entry.read_at < _USABLE_FOR
        }

    def has_read(self, symbol: str) -> bool:
        """Whether the source was already asked about ``symbol``, with or without a price."""
        return symbol in self._entries

    def is_open(self) -> bool:
        now = self._clock()
        opens_at, closes_at = session_hours(session_open_or_next(now))
        return opens_at <= now < closes_at

    def next_refresh(self) -> timedelta:
        """How long until a new price may exist: a minute, or after the next opening."""
        now = self._clock()
        late = self.delay + _LAST_PRICES
        opens_at, _ = session_hours(session_open_or_next(now - late))
        return max(REFRESH_EVERY, opens_at + self.delay - now)

    def _is_fresh(self, symbol: str, now: datetime) -> bool:
        entry = self._entries.get(symbol)
        return entry is not None and now < entry.expires_at

    def _read(self, symbols: list[str], done: Future) -> None:
        now = self._clock()
        expires_at = now + min(self.next_refresh(), _CLOSED_TTL)
        try:
            quotes = self._provider.fetch_quotes(symbols)
            entries = {s: _Entry(quotes.get(s), now, expires_at) for s in symbols}
        except Exception as error:
            # Sem preço atual a tela continua útil, com o último fechamento.
            logger.warning("Cotações de %s falharam: %s", self.source, error)
            entries = None
        with self._lock:
            if entries is None:
                self._paused_until = now + _PAUSE_AFTER_FAILURE
            else:
                self._entries |= entries
            for symbol in symbols:
                del self._pending[symbol]
        done.set_result(None)
