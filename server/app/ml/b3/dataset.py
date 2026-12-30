"""Features, targets and baselines of every (asset, session), in one long table.

Everything is counted in **sessions**: row ``t`` of the wide tables is one B3
session, so ``shift(h)`` lands on a session and never on a weekend (ADR-0007).
Features and baselines use sessions up to ``t``; only the ``target_*`` columns
look ahead, and they are empty while the horizon has not been reached.
"""

import numpy as np
import pandas as pd

from app.ml.b3.exclusions import without_unreliable
from app.ml.b3.history import History
from app.ml.b3.protocol import EWMA_DECAY, HORIZONS, MIN_HISTORY, QUANTILE_WINDOW, QUANTILES

# Uma falha curta da fonte repete o último preço; acima disso o trecho fica vazio.
_MAX_GAP = 5
# (0,1% ao dia)²: ativo parado não gera logaritmo de zero.
MIN_VARIANCE = 1e-6

VOLATILITY_FEATURES = (
    *(f"var_{n}" for n in (5, 21, 63, 252)),
    *(f"parkinson_{n}" for n in (1, 5, 21, 63)),
    *(f"garman_klass_{n}" for n in (5, 21)),
    *(f"ibov_var_{n}" for n in (5, 21, 63)),
)
RETURN_FEATURES = (
    *(f"return_{n}" for n in (5, 21, 63, 126)),
    "momentum_12_1",
    "distance_from_high",
    "max_return_21",
    "beta",
)
LIQUIDITY_FEATURES = ("traded_value", "traded_value_change", "illiquidity")
FEATURES = (*VOLATILITY_FEATURES, *RETURN_FEATURES, *LIQUIDITY_FEATURES)


def quantile_columns(horizon: int) -> list[str]:
    """Columns with the historical range of the asset (baseline), centered on no change."""
    return [f"base_q{round(level * 100)}_{horizon}" for level in QUANTILES]


def build_dataset(history: History) -> pd.DataFrame:
    """One row per asset and session with enough history.

    Returns:
        Columns ``symbol, asset_class, trade_date, session`` (position in the
        calendar), ``FEATURES``, ``base_*`` and ``target_*``.
    """
    bars, wide = _by_session(history)
    price, returns, index_price = _log_prices(wide, history.ibov)
    columns = {
        **_features(wide, price, returns, index_price.diff()),
        **_baselines(price, returns),
        **_targets(price, returns, index_price),
    }
    enough = returns.notna().cumsum() >= MIN_HISTORY
    frame = _stack(columns, wide["adj_close"].notna() & enough)
    asset_class = bars.drop_duplicates("symbol").set_index("symbol")["asset_class"]
    frame["asset_class"] = pd.Categorical(
        frame["symbol"].astype(str).map(asset_class), categories=["stock", "etf", "fii", "bdr"]
    )
    return frame


def realized_targets(history: History) -> pd.DataFrame:
    """Only the ``target_*`` columns, for any asset: what happened after each session.

    Same arithmetic as the training targets, so a published forecast is judged by
    the measure it was trained for.
    """
    _, wide = _by_session(history)
    return _stack(_targets(*_log_prices(wide, history.ibov)), wide["adj_close"].notna())


def _by_session(history: History) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    bars = without_unreliable(history.bars)
    # O calendário vem do Ibovespa: um pregão existe mesmo que algum ativo não tenha barra.
    sessions = history.ibov.index.union(bars["trade_date"].unique())
    return bars, {
        name: bars.pivot(index="trade_date", columns="symbol", values=name).reindex(sessions)
        for name in ("open", "high", "low", "close", "adj_close", "volume")
    }


def _log_prices(
    wide: dict[str, pd.DataFrame], ibov: pd.Series
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    price = np.log(wide["adj_close"].ffill(limit=_MAX_GAP))
    return price, price.diff(), np.log(ibov.reindex(price.index).ffill())


def _stack(columns: dict[str, pd.DataFrame], wanted: pd.DataFrame) -> pd.DataFrame:
    """Turn (session x asset) tables into one row per wanted cell."""
    sessions, assets = np.nonzero(wanted.to_numpy())
    keys = pd.DataFrame(
        {
            "symbol": pd.Categorical.from_codes(assets, wanted.columns),
            "trade_date": wanted.index[sessions],
            "session": sessions.astype(np.int32),
        }
    )
    values = {
        name: table.to_numpy(dtype=np.float32)[sessions, assets] for name, table in columns.items()
    }
    return pd.concat([keys, pd.DataFrame(values)], axis=1)


def _features(
    wide: dict[str, pd.DataFrame],
    price: pd.DataFrame,
    returns: pd.DataFrame,
    index_returns: pd.Series,
) -> dict[str, pd.DataFrame]:
    squared = returns**2
    log_range = np.log(wide["high"] / wide["low"])
    parkinson = log_range**2 / (4 * np.log(2))
    garman_klass = (
        0.5 * log_range**2 - (2 * np.log(2) - 1) * np.log(wide["close"] / wide["open"]) ** 2
    )
    traded_value = wide["close"] * wide["volume"]

    def log_mean(table: pd.DataFrame, window: int) -> pd.DataFrame:
        # Tolera pregões sem barra (ex.: 20/11/2020, ausente em metade dos ativos).
        mean = table.rolling(window, min_periods=max(1, window * 4 // 5)).mean()
        return np.log(mean.clip(lower=MIN_VARIANCE))

    def for_every_asset(series: pd.Series) -> pd.DataFrame:
        return pd.DataFrame({symbol: series for symbol in price.columns})

    features = {f"var_{n}": log_mean(squared, n) for n in (5, 21, 63, 252)}
    features |= {f"parkinson_{n}": log_mean(parkinson, n) for n in (1, 5, 21, 63)}
    features |= {f"garman_klass_{n}": log_mean(garman_klass, n) for n in (5, 21)}
    features |= {
        f"ibov_var_{n}": for_every_asset(log_mean(index_returns**2, n)) for n in (5, 21, 63)
    }
    features |= {f"return_{n}": price - price.shift(n) for n in (5, 21, 63, 126)}
    index_variance = index_returns.rolling(MIN_HISTORY).var()
    features |= {
        "momentum_12_1": price.shift(21) - price.shift(252),
        "distance_from_high": price - price.rolling(252, min_periods=126).max(),
        "max_return_21": returns.rolling(21, min_periods=16).max(),
        "beta": returns.rolling(MIN_HISTORY, min_periods=126)
        .cov(index_returns)
        .div(index_variance, axis=0),
        "traded_value": np.log1p(traded_value.rolling(21, min_periods=16).mean()),
        "traded_value_change": np.log1p(traded_value.rolling(5, min_periods=3).mean())
        - np.log1p(traded_value.rolling(63, min_periods=42).mean()),
        "illiquidity": np.log1p(
            (returns.abs() / traded_value.where(traded_value > 0) * 1e9)
            .rolling(21, min_periods=10)
            .mean()
        ),
    }
    return features


def _baselines(price: pd.DataFrame, returns: pd.DataFrame) -> dict[str, pd.DataFrame]:
    baselines = {}
    for horizon in HORIZONS:
        decay = EWMA_DECAY[horizon]
        variance = (returns**2).ewm(alpha=1 - decay, min_periods=63).mean()
        baselines[f"base_var_{horizon}"] = variance.clip(lower=MIN_VARIANCE)
        past = (price - price.shift(horizon)).rolling(QUANTILE_WINDOW, min_periods=126)
        # Em volta do preço de hoje: a alta (ou a queda) do período não se promete de novo.
        middle = past.median()
        for level, column in zip(QUANTILES, quantile_columns(horizon), strict=True):
            baselines[column] = past.quantile(level) - middle
    return baselines


def _targets(
    price: pd.DataFrame, returns: pd.DataFrame, index_price: pd.Series
) -> dict[str, pd.DataFrame]:
    targets = {}
    for horizon in HORIZONS:
        variance = (returns**2).rolling(horizon).mean().shift(-horizon)
        # Um buraco no meio do caminho invalida os três alvos, não só a volatilidade.
        future = (price.shift(-horizon) - price).where(variance.notna())
        targets[f"target_var_{horizon}"] = variance.clip(lower=MIN_VARIANCE)
        targets[f"target_return_{horizon}"] = future
        targets[f"target_relative_{horizon}"] = future.sub(
            index_price.shift(-horizon) - index_price, axis=0
        )
    return targets
