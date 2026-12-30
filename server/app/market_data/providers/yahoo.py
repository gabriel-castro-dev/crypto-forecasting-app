"""Yahoo Finance chart API: daily bars for B3 assets and the Ibovespa."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from urllib.parse import quote

import httpx

from app.market_data.http import get_json
from app.market_data.models import BenchmarkPoint, DailyBar, MarketDataError, Split

_URL = "https://query1.finance.yahoo.com/v8/finance/chart/"
_IBOV = "^BVSP"
# A barra diária leva a hora de abertura (manhã), então UTC-3 dá a data certa
# também nos anos em que houve horário de verão.
_SAO_PAULO = timezone(timedelta(hours=-3))


class YahooDailyBars:
    source = "yahoo"

    def __init__(self, client: httpx.Client):
        self._client = client

    def _fetch(self, symbol: str, start: date, **more: str) -> dict:
        ticker = symbol if symbol.startswith("^") else f"{symbol}.SA"
        now = datetime.now(timezone.utc)
        return get_json(
            self._client,
            _URL + quote(ticker),
            {
                "period1": int(
                    datetime(start.year, start.month, start.day, tzinfo=timezone.utc).timestamp()
                ),
                "period2": int((now + timedelta(days=1)).timestamp()),
                "interval": "1d",
                **more,
            },
        )

    def fetch_splits(self, symbol: str, start: date) -> list[Split]:
        payload = self._fetch(symbol, start, events="split")
        try:
            events = payload["chart"]["result"][0].get("events", {}).get("splits", {})
            splits = [
                Split(
                    datetime.fromtimestamp(event["date"], _SAO_PAULO).date(),
                    Decimal(str(event["numerator"])) / Decimal(str(event["denominator"])),
                )
                for event in events.values()
            ]
        except (KeyError, IndexError, TypeError, AttributeError, ArithmeticError):
            raise MarketDataError(f"Formato inesperado do Yahoo para {symbol}") from None
        return sorted(splits, key=lambda split: split.ex_date)

    def fetch_bars(self, symbol: str, start: date) -> list[DailyBar]:
        payload = self._fetch(symbol, start)
        try:
            result = payload["chart"]["result"][0]
            quotes = result["indicators"]["quote"][0]
            timestamps = result.get("timestamp") or []
            if not timestamps:
                return []
            columns = [quotes[name] for name in ("open", "high", "low", "close", "volume")]
            adjusted = result["indicators"]["adjclose"][0]["adjclose"]
        except (KeyError, IndexError, TypeError):
            raise MarketDataError(f"Formato inesperado do Yahoo para {symbol}") from None

        # Por data: o Yahoo às vezes repete o último dia (barra diária e cotação ao vivo).
        bars: dict[date, DailyBar] = {}
        for moment, open_, high, low, close, volume, adj_close in zip(
            timestamps, *columns, adjusted, strict=True
        ):
            if None in (open_, high, low, close, adj_close):
                continue
            day = datetime.fromtimestamp(moment, _SAO_PAULO).date()
            bars[day] = DailyBar(day, open_, high, low, close, adj_close, int(volume or 0))
        return [bars[day] for day in sorted(bars)]


class YahooIbovespa:
    source = "yahoo"

    def __init__(self, client: httpx.Client):
        self._bars = YahooDailyBars(client)

    def fetch_values(self, start: date) -> list[BenchmarkPoint]:
        return [
            BenchmarkPoint(bar.trade_date, bar.close) for bar in self._bars.fetch_bars(_IBOV, start)
        ]
