"""Closes of earlier days for assets the database does not have yet (ADR-0015).

An asset enters the database the morning after it enters a portfolio. Until then its closes
come from a public source, are kept only in memory and never include the current day: the
price of the day needs a contract with B3, and the one of an earlier day does not.
"""

from collections.abc import Callable, Collection
from datetime import date, datetime, time, timedelta, timezone

from app.market_data.ports import PastClosesProvider
from app.services.shared_reads import SharedReads

_BRASILIA = timezone(timedelta(hours=-3))
# A fonte às vezes publica o fechamento da véspera só de madrugada.
_LIFETIME = timedelta(hours=1)
_USABLE_FOR = timedelta(days=1)
# Hora em que a coleta do dia já gravou o fechamento da véspera.
_COLLECTED_AT = time(8)

Closes = list[tuple[date, float]]


class PreviousCloses:
    def __init__(self, provider: PastClosesProvider, clock: Callable[[], datetime] | None = None):
        self.source = provider.source
        self._provider = provider
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._reads: SharedReads[Closes] = SharedReads(
            f"Fechamentos de {provider.source}",
            self._fetch,
            lambda: _LIFETIME,
            _USABLE_FOR,
            self._clock,
        )

    def get(self, symbols: Collection[str]) -> dict[str, Closes]:
        """Closes by symbol, oldest first. It never raises: what is missing is left out."""
        return self._reads.get(symbols)

    def next_refresh(self) -> timedelta:
        """How long until the close of another day may exist."""
        now = self._clock().astimezone(_BRASILIA)
        moment = datetime.combine(now.date(), _COLLECTED_AT, _BRASILIA)
        return (moment if moment > now else moment + timedelta(days=1)) - now

    def _fetch(self, symbols: Collection[str]) -> dict[str, Closes]:
        # Filtrado ao ler: depois da meia-noite, o preço parcial de hoje passaria por ontem.
        today = self._clock().astimezone(_BRASILIA).date()
        found = self._provider.fetch_past_closes(symbols)
        series = {s: [row for row in rows if row[0] < today] for s, rows in found.items()}
        return {symbol: rows for symbol, rows in series.items() if rows}
