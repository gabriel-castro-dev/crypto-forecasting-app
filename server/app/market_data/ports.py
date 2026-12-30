"""Interfaces each external source implements (ADR-0006).

Jobs depend on these protocols only, so replacing a source means writing one
adapter in ``providers/`` and changing where it is built in ``jobs.py``.
"""

from datetime import date
from typing import Protocol

from app.market_data.models import BenchmarkPoint, DailyBar, ListedAsset, Split


class DailyBarsProvider(Protocol):
    source: str

    def fetch_bars(self, symbol: str, start: date) -> list[DailyBar]:
        """Bars from ``start`` until now, oldest first."""
        ...


class SplitsProvider(Protocol):
    def fetch_splits(self, symbol: str, start: date) -> list[Split]:
        """Splits, reverse splits and free shares with ex-date from ``start`` on."""
        ...


class BenchmarkProvider(Protocol):
    source: str

    def fetch_values(self, start: date) -> list[BenchmarkPoint]:
        """Values from ``start`` until now, oldest first."""
        ...


class AssetCatalogProvider(Protocol):
    def list_assets(self) -> list[ListedAsset]:
        """Tradable assets, in no particular order."""
        ...
