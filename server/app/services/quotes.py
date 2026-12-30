"""Last known price of any asset, whichever market it belongs to."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.market_data.models import Market
from app.repositories.daily_bars_repository import DailyBarsRepository
from app.repositories.tickers_repository import TickersRepository

# Folga para achar o último fechamento, mesmo com feriados seguidos.
_LOOKBACK = timedelta(days=15)


@dataclass(frozen=True, slots=True)
class Quote:
    """``at`` is known only in crypto, whose price changes during the day."""

    price: Decimal
    date: date
    at: datetime | None = None


class Quotes:
    def __init__(self, bars: DailyBarsRepository, tickers: TickersRepository):
        self._bars = bars
        self._tickers = tickers

    def last(self, market: Market, assets: Collection[dict]) -> dict[str, Quote]:
        """Quote by symbol; an asset without a recent price is left out."""
        if not assets:
            return {}
        if market is Market.CRYPTO:
            return self._crypto({asset["symbol"] for asset in assets})
        symbols = {asset["id"]: asset["symbol"] for asset in assets}
        start = datetime.now(timezone.utc).date() - _LOOKBACK
        return {
            symbols[asset_id]: Quote(
                Decimal(str(bars[-1][1])).quantize(Decimal("0.01")), bars[-1][0]
            )
            for asset_id, bars in self._bars.closes_by_asset(symbols, start).items()
            if bars
        }

    def _crypto(self, symbols: set[str]) -> dict[str, Quote]:
        quotes = {}
        for row in self._tickers.get_latest_24h_snapshots(tracked=True):
            if row["symbol"] in symbols and row["last_price"] and row["close_time"]:
                at = datetime.fromisoformat(row["close_time"])
                at = at if at.tzinfo else at.replace(tzinfo=timezone.utc)
                quotes[row["symbol"]] = Quote(Decimal(str(row["last_price"])), at.date(), at)
        return quotes
