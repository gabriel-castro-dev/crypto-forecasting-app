"""Current prices, read from a public source and kept only in memory (ADR-0015)."""

from collections.abc import Callable, Collection
from datetime import datetime, timedelta, timezone

from app.market_data.calendar import is_session_open, session_hours, session_open_or_next
from app.market_data.models import LiveQuote
from app.market_data.ports import LiveQuotesProvider
from app.services.shared_reads import SharedReads

REFRESH_EVERY = timedelta(seconds=60)
_CLOSED_TTL = timedelta(minutes=30)
# Com a fonte fora do ar, o preço guardado ainda serve por um tempo: a hora dele vai junto.
_USABLE_FOR = timedelta(hours=1)
# Em 29/12/2026, o preço final de um ETF saiu às 18:19, com o pregão encerrado às 18:00.
_LAST_PRICES = timedelta(minutes=20)


class LiveQuotes:
    """Quotes of the session in progress, shared by everyone in the process."""

    def __init__(self, provider: LiveQuotesProvider, clock: Callable[[], datetime] | None = None):
        self._provider = provider
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._reads: SharedReads[LiveQuote] = SharedReads(
            f"Cotações de {provider.source}",
            provider.fetch_quotes,
            lambda: min(self.next_refresh(), _CLOSED_TTL),
            _USABLE_FOR,
            self._clock,
        )

    @property
    def source(self) -> str:
        return self._provider.source

    @property
    def delay(self) -> timedelta:
        return self._provider.delay

    def get(self, symbols: Collection[str]) -> dict[str, LiveQuote]:
        """Quote by symbol. It never raises: what could not be read is left out."""
        return self._reads.get(symbols)

    def has_read(self, symbol: str) -> bool:
        """Whether the source was already asked about ``symbol``, with or without a price."""
        return self._reads.has_read(symbol)

    def is_open(self) -> bool:
        return is_session_open(self._clock())

    def next_refresh(self) -> timedelta:
        """How long until a new price may exist: a minute, or after the next opening."""
        now = self._clock()
        late = self.delay + _LAST_PRICES
        opens_at, _ = session_hours(session_open_or_next(now - late))
        return max(REFRESH_EVERY, opens_at + self.delay - now)
