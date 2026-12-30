"""Official dollar rate, read from the Central Bank and kept only in memory."""

from collections.abc import Collection
from datetime import date, datetime, timedelta, timezone
from typing import Protocol

from app.market_data.models import BenchmarkPoint
from app.services.shared_reads import SharedReads

_KEY = "USD"
# Feriado prolongado cabe com folga; o suficiente para o último pregão e o anterior.
_PERIOD = timedelta(days=20)


class DollarProvider(Protocol):
    def fetch_values(self, start: date) -> list[BenchmarkPoint]: ...


class OfficialDollar:
    def __init__(self, provider: DollarProvider):
        self._provider = provider
        self._reads: SharedReads[list[BenchmarkPoint]] = SharedReads(
            "Dólar oficial", self._fetch, lambda: timedelta(hours=1), timedelta(days=1)
        )

    def on(self, day: date) -> tuple[float, float | None] | None:
        """Rate of ``day`` and its change, in percent, from the rate before it.

        ``None`` when the source has nothing for the day or does not answer. It never raises.
        """
        points = [p for p in self._reads.get([_KEY]).get(_KEY, []) if p.date <= day]
        if not points or points[-1].date != day:
            return None
        rate = points[-1].value
        change = 100 * (rate / points[-2].value - 1) if len(points) > 1 else None
        return rate, change

    def _fetch(self, _keys: Collection[str]) -> dict[str, list[BenchmarkPoint]]:
        start = datetime.now(timezone.utc).date() - _PERIOD
        return {_KEY: sorted(self._provider.fetch_values(start), key=lambda point: point.date)}
