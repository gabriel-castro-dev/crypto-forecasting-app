"""Interfaces each external source implements (ADR-0006).

Jobs depend on these protocols only, so replacing a source means writing one
adapter in ``providers/`` and changing where it is built in ``jobs.py``.
"""

from collections.abc import Collection
from datetime import date, timedelta
from typing import Protocol

from app.market_data.models import (
    AnnouncedSplit,
    AssetClass,
    AssetProfile,
    BenchmarkPoint,
    CorporateEvent,
    DailyBar,
    FundQuote,
    ListedAsset,
    ListedFund,
    LiveQuote,
    NoticeBatch,
)


class DailyBarsProvider(Protocol):
    source: str

    def fetch_bars(self, symbol: str, start: date) -> list[DailyBar]:
        """Bars from ``start`` until now, oldest first."""
        ...


class LiveQuotesProvider(Protocol):
    """Prices during the session. ``delay`` is how old the source says a new trade is."""

    source: str
    delay: timedelta

    def fetch_quotes(self, symbols: Collection[str]) -> dict[str, LiveQuote]:
        """Quote by symbol, in one attempt; a symbol the source does not know is left out.

        A person is waiting for the answer: it fails fast instead of trying again.
        """
        ...


class PastClosesProvider(Protocol):
    source: str

    def fetch_past_closes(self, symbols: Collection[str]) -> dict[str, list[tuple[date, float]]]:
        """Closes of about two years by symbol, oldest first, on the scale of today's units.

        The last one may be a price of the session in progress: whoever calls decides about
        it. One attempt, as in ``LiveQuotesProvider``; what is unknown is left out.
        """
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


class FundsProvider(Protocol):
    """Registry and daily quotas of investment funds."""

    source: str

    def list_funds(self) -> list[ListedFund]: ...

    def fetch_quotes(self, month: date, cnpjs: Collection[str]) -> list[FundQuote]:
        """Quotas of one month, given by its first day, for the given funds only."""
        ...


class PayoutNoticesProvider(Protocol):
    """Announcements in the order they are published, for every issuer at once."""

    source: str

    def fetch_notices(self, since: date) -> NoticeBatch:
        """Notices delivered from ``since`` until now, amendments already applied.

        The adapter widens the period by itself when the source publishes late.
        """
        ...


class AssetRegistryProvider(Protocol):
    """What the exchange has on record for one asset."""

    source: str

    def fetch_profile(self, symbol: str, asset_class: AssetClass) -> AssetProfile: ...

    def fetch_events(self, symbol: str) -> list[CorporateEvent]:
        """Payouts of the last twelve months and the announced ones, of any share
        class of the same issuer. Within that period the list is complete."""
        ...

    def fetch_splits(self, symbol: str) -> list[AnnouncedSplit]:
        """Splits, reverse splits and bonuses since ``HISTORY_START``, scheduled ones
        included, of any share class of the same issuer. One per share class and day."""
        ...
