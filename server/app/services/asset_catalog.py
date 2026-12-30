"""One way to read assets and daily bars, whichever market they belong to (ADR-0007).

B3 lives in ``assets``/``daily_bars``. Crypto still lives in ``symbols`` and
``klines_1d`` and is translated here, so callers never branch on the market.
"""

from datetime import date, datetime, time, timezone

from app.core.timeframe import Timeframe
from app.market_data.models import AssetClass, Market
from app.repositories.assets_repository import AssetsRepository
from app.repositories.daily_bars_repository import DailyBarsRepository
from app.repositories.klines_repository import KlinesRepository
from app.repositories.symbols_repository import SymbolsRepository


class AssetCatalog:
    def __init__(
        self,
        assets: AssetsRepository,
        bars: DailyBarsRepository,
        symbols: SymbolsRepository,
        klines: KlinesRepository,
    ):
        self._assets = assets
        self._bars = bars
        self._symbols = symbols
        self._klines = klines

    def search(
        self, market: Market | None, asset_class: AssetClass | None, text: str | None, limit: int
    ) -> list[dict]:
        """Assets in alphabetical order of symbol.

        Without a market both are searched: symbols that start with ``text`` come first,
        and B3 comes before crypto.
        """
        if market is None:
            found = [
                asset for each in Market for asset in self.search(each, asset_class, text, limit)
            ]
            prefix = (text or "").upper()
            return sorted(found, key=lambda a: not a["symbol"].startswith(prefix))[:limit]
        if market is Market.B3:
            return self._assets.search(market, asset_class, text, limit)
        if asset_class not in (None, AssetClass.CRYPTO):
            return []
        wanted = (text or "").upper()
        return [asset for asset in self._crypto_assets() if wanted in asset["symbol"]][:limit]

    def find(self, market: Market, symbol: str) -> dict | None:
        if market is Market.B3:
            return self._assets.find(market, symbol)
        return next((a for a in self._crypto_assets() if a["symbol"] == symbol), None)

    def bars(
        self, asset: dict, limit: int, start: date | None = None, end: date | None = None
    ) -> list[dict]:
        """Daily bars of an asset returned by this catalog, newest first.

        Only closed days: the crypto job also stores the candle of the current day, whose
        close is still moving (ADR-0004).
        """
        if asset["market"] == Market.B3:
            return self._bars.query(asset["id"], limit, start, end)
        rows = self._klines.query_klines(
            Timeframe.D1,
            symbol=asset["symbol"],
            limit=limit + 1,  # a vela aberta sai logo abaixo
            start=datetime.combine(start, time.min, timezone.utc) if start else None,
            end=datetime.combine(end, time.max, timezone.utc) if end else None,
        )
        now = datetime.now(timezone.utc)
        closed = [
            row
            for row in rows
            if not row.get("close_time") or datetime.fromisoformat(row["close_time"]) <= now
        ]
        return [
            {
                **row,
                "trade_date": row["open_time"][:10],
                "adj_close": row["close"],
                "source": "binance",
            }
            for row in closed[:limit]
        ]

    def _crypto_assets(self) -> list[dict]:
        return [
            {
                "market": Market.CRYPTO,
                "symbol": row["symbol"],
                "name": row["symbol"],
                "asset_class": AssetClass.CRYPTO,
                "currency": "USDT",
                "forecast_enabled": True,
            }
            for row in self._symbols.list_symbols(tracked=True)
        ]
