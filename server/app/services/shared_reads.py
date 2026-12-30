"""Answers of an outside source, kept in memory and shared by everyone in the process."""

import logging
from collections.abc import Callable, Collection, Mapping
from concurrent.futures import Future, wait
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from threading import Lock

logger = logging.getLogger(__name__)

_PAUSE_AFTER_FAILURE = timedelta(seconds=60)
_WAIT_FOR_OTHERS = timedelta(seconds=8)
# O servidor gratuito tem 512 MB: guarda só os ativos pedidos por último.
_MAX_ENTRIES = 300


@dataclass(frozen=True, slots=True)
class _Entry[T]:
    """``value`` is ``None`` for an asset the source does not know."""

    value: T | None
    read_at: datetime
    expires_at: datetime


class SharedReads[T]:
    """It is safe to call from many threads. People asking for the same asset together cause
    a single call to the source, and a failing source is left alone for a minute.

    Args:
        fetch: Answer by symbol, in one attempt; what is unknown is left out.
        lifetime: How long an answer read now is the latest one.
        usable_for: With the source out, for how long the last answer still serves.
    """

    def __init__(
        self,
        name: str,
        fetch: Callable[[Collection[str]], Mapping[str, T]],
        lifetime: Callable[[], timedelta],
        usable_for: timedelta,
        clock: Callable[[], datetime] | None = None,
    ):
        self._name = name
        self._fetch = fetch
        self._lifetime = lifetime
        self._usable_for = usable_for
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._lock = Lock()
        self._entries: dict[str, _Entry[T]] = {}
        self._pending: dict[str, Future] = {}
        self._paused_until = datetime.min.replace(tzinfo=timezone.utc)

    def get(self, symbols: Collection[str]) -> dict[str, T]:
        """Answer by symbol. It never raises: what could not be read is left out."""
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
            symbol: entry.value
            for symbol, entry in found.items()
            if entry and entry.value is not None and now - entry.read_at < self._usable_for
        }

    def has_read(self, symbol: str) -> bool:
        """Whether the source was already asked about ``symbol``, with or without an answer."""
        return symbol in self._entries

    def _is_fresh(self, symbol: str, now: datetime) -> bool:
        entry = self._entries.get(symbol)
        return entry is not None and now < entry.expires_at

    def _read(self, symbols: list[str], done: Future) -> None:
        now = self._clock()
        expires_at = now + self._lifetime()
        try:
            answers = self._fetch(symbols)
            entries = {s: _Entry(answers.get(s), now, expires_at) for s in symbols}
        except Exception as error:
            # Sem a fonte a tela continua útil, com o que está gravado.
            logger.warning("%s falharam: %s", self._name, error)
            entries = None
        with self._lock:
            if entries is None:
                self._paused_until = now + _PAUSE_AFTER_FAILURE
            else:
                for symbol, entry in entries.items():
                    self._entries.pop(symbol, None)  # volta para o fim da fila
                    self._entries[symbol] = entry
                for symbol in list(self._entries)[: max(len(self._entries) - _MAX_ENTRIES, 0)]:
                    del self._entries[symbol]
            for symbol in symbols:
                del self._pending[symbol]
        done.set_result(None)
