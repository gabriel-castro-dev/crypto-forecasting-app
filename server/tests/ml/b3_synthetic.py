"""Synthetic B3 history: no network, realistic enough for the models to run."""

import numpy as np
import pandas as pd

from app.ml.b3.history import History

CLASSES = ("stock", "stock", "stock", "fii", "etf", "bdr")


def synthetic_history(sessions: int = 420, assets: int = 24, seed: int = 7) -> History:
    """Prices whose volatility clusters by asset, on business days from 2022."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2022-01-03", periods=sessions)
    market = rng.normal(0, 0.01, sessions)
    tables = []
    for asset in range(assets):
        level = 0.008 + 0.002 * (asset % 8)
        cycle = 1 + 0.6 * np.sin(np.arange(sessions) / 40 + asset)
        close = 20 * np.exp(np.cumsum(0.8 * market + rng.normal(0, 1, sessions) * level * cycle))
        opened = close * np.exp(rng.normal(0, 0.003, sessions))
        spread = np.abs(rng.normal(0, 0.006, sessions)) + 0.001
        tables.append(
            pd.DataFrame(
                {
                    "symbol": f"AAA{asset:02d}",
                    "asset_class": CLASSES[asset % len(CLASSES)],
                    "trade_date": days,
                    "open": opened,
                    "high": np.maximum(opened, close) * (1 + spread),
                    "low": np.minimum(opened, close) * (1 - spread),
                    "close": close,
                    "adj_close": close * 0.9,
                    "volume": rng.integers(100_000, 900_000, sessions),
                }
            )
        )
    ibov = pd.Series(100_000 * np.exp(np.cumsum(market)), index=days, name="value")
    return History(pd.concat(tables, ignore_index=True), ibov)
