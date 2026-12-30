"""Yahoo Finance: daily bars for B3 assets and the Ibovespa, and delayed quotes."""

from collections.abc import Callable, Collection
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from itertools import batched
from urllib.parse import quote

import httpx

from app.market_data.http import get_json
from app.market_data.models import BenchmarkPoint, DailyBar, LiveQuote, MarketDataError

_URL = "https://query1.finance.yahoo.com/v8/finance/chart/"
_SPARK_URL = "https://query1.finance.yahoo.com/v8/finance/spark"
_SPARK_LIMIT = 20  # acima disso, responde 400
_IBOV = "^BVSP"
# A barra diária leva a hora de abertura (manhã), então UTC-3 dá a data certa
# também nos anos em que houve horário de verão.
_SAO_PAULO = timezone(timedelta(hours=-3))


class YahooDailyBars:
    source = "yahoo"

    def __init__(self, client: httpx.Client):
        self._client = client

    def fetch_bars(self, symbol: str, start: date) -> list[DailyBar]:
        ticker = symbol if symbol.startswith("^") else f"{symbol}.SA"
        now = datetime.now(timezone.utc)
        payload = get_json(
            self._client,
            _URL + quote(ticker),
            {
                "period1": int(
                    datetime(start.year, start.month, start.day, tzinfo=timezone.utc).timestamp()
                ),
                "period2": int((now + timedelta(days=1)).timestamp()),
                "interval": "1d",
            },
        )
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


class YahooQuotes:
    """Last trade and past closes of B3 assets, up to 20 per call.

    Yahoo gets B3 prices 15 minutes late: https://help.yahoo.com/kb/SLN2310.html
    """

    source = "yahoo"
    delay = timedelta(minutes=15)

    def __init__(self, client: httpx.Client):
        self._client = client

    def fetch_quotes(self, symbols: Collection[str]) -> dict[str, LiveQuote]:
        return self._fetch(symbols, "1d", _read_quote)

    def fetch_past_closes(self, symbols: Collection[str]) -> dict[str, list[tuple[date, float]]]:
        return self._fetch(symbols, "2y", _read_closes)

    def _fetch[T](
        self, symbols: Collection[str], period: str, read: Callable[[object], T | None]
    ) -> dict[str, T]:
        found = {}
        for batch in batched(symbols, _SPARK_LIMIT):
            params = {
                "symbols": ",".join(f"{symbol}.SA" for symbol in batch),
                "range": period,
                "interval": "1d",
            }
            payload = get_json(self._client, _SPARK_URL, params, attempts=1)
            if not isinstance(payload, dict):
                raise MarketDataError("Formato inesperado das cotações do Yahoo")
            for symbol in batch:
                answer = read(payload.get(f"{symbol}.SA"))
                if answer:
                    found[symbol] = answer
        return found


def _read_closes(row: object) -> list[tuple[date, float]] | None:
    try:
        closes = {
            datetime.fromtimestamp(at, _SAO_PAULO).date(): float(close)
            for at, close in zip(row["timestamp"], row["close"], strict=True)
            if close and close > 0
        }
    except (LookupError, OSError, TypeError, ValueError):
        return None
    return sorted(closes.items())


def _read_quote(row: object) -> LiveQuote | None:
    """``None`` for what has no usable price: one bad asset never spoils the others."""
    try:
        price, at = row["close"][-1], row["timestamp"][-1]
        previous = row.get("chartPreviousClose")
        if not price > 0:
            return None
        return LiveQuote(
            price=_cents(price),
            at=datetime.fromtimestamp(at, timezone.utc),
            previous_close=_cents(previous) if previous and previous > 0 else None,
        )
    except (ArithmeticError, AttributeError, LookupError, OSError, TypeError):
        return None


def _cents(value: float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))
