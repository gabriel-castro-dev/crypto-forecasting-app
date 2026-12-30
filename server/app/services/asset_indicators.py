"""Risk and trend numbers of one asset, calculated from its daily bars.

Trend (averages, RSI, MACD) uses ``close``, the price on the chart. Risk (volatility,
beta, drawdown) uses ``adj_close``, so a payout does not look like a fall.
"""

import numpy as np
import pandas as pd

from app.feature_engineering.transforms.registry import registry
from app.feature_engineering.transforms.technical_indicators import TechnicalIndicatorsTransform
from app.market_data.models import Benchmark, Market, VolatilityLevel
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.services.asset_catalog import AssetCatalog

# Pregões em 12 meses.
SESSIONS_PER_YEAR = {Market.B3: 252, Market.CRYPTO: 365}
# Menos que isso não sustenta um número anual. A view asset_daily_summary usa o mesmo piso.
_MIN_RETURNS = 60
# EMA 26 mais as 9 sessões da linha de sinal.
_MACD_WARM_UP = 35
_LONGEST_AVERAGE = 200
_CRYPTO_REFERENCE = "BTCUSDT"
_CHART_COLUMNS = ["trade_date", "sma_20", "sma_50", "sma_200", "rsi_14"]


def volatility_level(volatility_pct: float | None) -> VolatilityLevel | None:
    """Annual volatility in words (limits of Design.md §10)."""
    if volatility_pct is None:
        return None
    if volatility_pct < 25:
        return VolatilityLevel.LOW
    if volatility_pct <= 40:
        return VolatilityLevel.MEDIUM
    if volatility_pct <= 60:
        return VolatilityLevel.HIGH
    return VolatilityLevel.VERY_HIGH


def change_pct(bars: list[dict]) -> float | None:
    """Change between the two most recent bars, given newest first."""
    return (bars[0]["close"] / bars[1]["close"] - 1) * 100 if len(bars) > 1 else None


def volatility_pct(bars: list[dict], market: Market) -> float | None:
    """Annualized volatility of the last 12 months, given bars newest first."""
    year = SESSIONS_PER_YEAR[market]
    prices = np.array([bar["adj_close"] for bar in bars[: year + 1]], dtype=float)
    if len(prices) <= _MIN_RETURNS:
        return None
    return float(np.diff(np.log(prices)).std(ddof=1) * np.sqrt(year) * 100)


class AssetIndicators:
    def __init__(self, catalog: AssetCatalog, benchmarks: BenchmarksRepository):
        self._catalog = catalog
        self._benchmarks = benchmarks

    def calculate(self, asset: dict, history: int) -> dict:
        """Latest indicators plus ``history`` sessions of the chart lines, newest first.

        A number without enough sessions behind it is ``None``.
        """
        market = Market(asset["market"])
        year = SESSIONS_PER_YEAR[market]
        bars = self._catalog.bars(asset, max(history, year + 1) + _LONGEST_AVERAGE - 1)
        result = {"beta_reference": self._reference_name(market), "history": []}
        if not bars:
            return result
        frame = _with_trend(bars)
        volatility = volatility_pct(bars, market)
        result |= frame.iloc[-1].to_dict()
        result |= {
            "volatility_pct": volatility,
            "volatility_level": volatility_level(volatility),
            "beta": self._beta(market, bars[: year + 1]),
            "max_drawdown_12m_pct": _max_drawdown_pct(frame["adj_close"].tail(year)),
            "history": frame[_CHART_COLUMNS].tail(history).iloc[::-1].to_dict("records"),
        }
        return result

    @staticmethod
    def _reference_name(market: Market) -> str:
        return Benchmark.IBOV if market is Market.B3 else _CRYPTO_REFERENCE

    def _beta(self, market: Market, bars: list[dict]) -> float | None:
        if market is Market.B3:
            points = self._benchmarks.query(Benchmark.IBOV, limit=len(bars))
            reference = {point["date"]: point["value"] for point in points}
        else:
            bitcoin = {"market": Market.CRYPTO, "symbol": _CRYPTO_REFERENCE}
            points = self._catalog.bars(bitcoin, limit=len(bars))
            reference = {point["trade_date"]: point["adj_close"] for point in points}
        # Só dias em que os dois têm preço; assim os retornos cobrem o mesmo intervalo.
        prices = np.array(
            [
                (bar["adj_close"], reference[bar["trade_date"]])
                for bar in bars
                if bar["trade_date"] in reference
            ],
            dtype=float,
        )
        if len(prices) <= _MIN_RETURNS:
            return None
        covariance = np.cov(np.diff(np.log(prices), axis=0), rowvar=False)
        return float(covariance[0, 1] / covariance[1, 1]) if covariance[1, 1] > 0 else None


def _with_trend(bars: list[dict]) -> pd.DataFrame:
    """Bars oldest first with the indicator columns; missing values are ``None``."""
    frame = pd.DataFrame(bars, columns=["trade_date", "close", "adj_close", "volume"])
    frame = frame.iloc[::-1].reset_index(drop=True).assign(symbol="")
    for period in (20, 50, _LONGEST_AVERAGE):
        frame[f"sma_{period}"] = registry.get("sma")(frame, period)
    deviation = registry.get("avg_price_deviation")(frame, _LONGEST_AVERAGE)
    frame["deviation_sma_200_pct"] = deviation * 100
    frame["rsi_14"] = registry.get("rsi")(frame, 14)
    macd = registry.get("ema")(frame, 12) - registry.get("ema")(frame, 26)
    signal = TechnicalIndicatorsTransform.calculate_macd_signal(macd)
    warm = frame.index >= _MACD_WARM_UP - 1
    frame["macd"] = macd.where(warm)
    frame["macd_signal"] = signal.where(warm)
    frame["macd_histogram"] = (macd - signal).where(warm)
    average_volume = registry.get("sma")(frame, 20, "volume")
    frame["volume_ratio"] = frame["volume"] / average_volume.where(average_volume > 0)
    return frame.astype(object).where(frame.notna(), None)


def _max_drawdown_pct(prices: pd.Series) -> float:
    prices = prices.astype(float)
    return float((prices / prices.cummax() - 1).min() * 100)
