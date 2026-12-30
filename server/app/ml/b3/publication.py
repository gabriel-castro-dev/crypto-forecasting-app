"""What the daily job publishes and how it is later compared with reality.

Pure functions over tables: reading and writing stay in ``main.py``.
"""

import numpy as np
import pandas as pd

from app.market_data.calendar import session_after
from app.ml.b3.dataset import build_dataset, realized_targets
from app.ml.b3.history import History
from app.ml.b3.models import CANDIDATES
from app.ml.b3.protocol import HORIZONS
from app.ml.b3.targets import Target, baseline
from app.repositories.asset_forecasts_repository import (
    CENTERED,
    CENTERED_OUTSIDE_UNIVERSE,
)

_SESSIONS_PER_YEAR = 252
# Abaixo disso, a coleta do dia ainda não terminou.
_MIN_SHARE_OF_ASSETS = 0.5


class OutdatedPricesError(Exception):
    """Too few assets have the last session: publishing now would miss most of them."""


def approved_models(cycle: dict) -> dict[tuple[Target, int], str]:
    """Models that passed the gate of the research cycle, by target and horizon."""
    return {
        (Target(decision["target"]), decision["horizon"]): decision["model"]
        for decision in cycle["decisions"]
        if decision["model"]
    }


def forecast_rows(
    history: History,
    approved: dict[tuple[Target, int], str],
    min_share: float = _MIN_SHARE_OF_ASSETS,
) -> list[dict]:
    """Forecasts of every asset with enough history, from the last session.

    Args:
        history: Prices up to the last closed session.
        approved: Output of ``approved_models``. What is missing uses the baseline,
            except relative strength, which is then left empty.
        min_share: Part of the assets that must have the last session.

    Returns:
        Rows of ``asset_forecasts`` with ``symbol`` in place of ``asset_id``.
    """
    dataset = build_dataset(history)
    origin = history.ibov.index.max()
    today = dataset[dataset["trade_date"] == origin].reset_index(drop=True)
    listed = history.bars["symbol"].nunique()
    if len(today) < min_share * listed:
        raise OutdatedPricesError(f"{len(today)} de {listed} ativos com preço de {origin.date()}")
    if today.empty:
        return []

    def predict(target: Target, horizon: int) -> tuple[np.ndarray, str | None]:
        name = approved.get((target, horizon))
        if name is None:
            return baseline(target, today, horizon), None
        # Alvo conhecido = horizonte já encerrado na origem: nada do futuro entra.
        train = dataset[dataset[target.column(horizon)].notna()]
        return CANDIDATES[target][name]().fit(train, horizon).predict(today), name

    closes = history.bars[history.bars["trade_date"] == origin].set_index("symbol")["close"]
    rows = []
    for horizon in HORIZONS:
        variance, volatility_model = predict(Target.VOLATILITY, horizon)
        quantiles, range_model = predict(Target.RANGE, horizon)
        relative, relative_model = predict(Target.RELATIVE, horizon)
        table = pd.DataFrame(
            {
                "symbol": today["symbol"].astype(str),
                "origin_date": origin.date().isoformat(),
                "horizon_sessions": horizon,
                "target_date": session_after(origin.date(), horizon).isoformat(),
                "origin_close": today["symbol"].astype(str).map(closes),
                "return_q10": quantiles[:, 0],
                "return_q50": quantiles[:, 1],
                "return_q90": quantiles[:, 2],
                "range_model": range_model or CENTERED,
                "range_is_fallback": range_model is None,
                "volatility": np.sqrt(variance * _SESSIONS_PER_YEAR),
                "usual_volatility": np.sqrt(np.exp(today["var_252"]) * _SESSIONS_PER_YEAR),
                "volatility_model": volatility_model or "ewma",
                "volatility_is_fallback": volatility_model is None,
            }
        )
        complete = table.notna().all(axis=1)
        table["relative_percentile"] = _percentile(relative) if relative_model else None
        table["relative_model"] = relative_model
        rows += table[complete].to_dict(orient="records")
    return rows


def historical_rows(history: History) -> list[dict]:
    """Historical ranges of assets outside the universe, for the portfolios that hold them.

    They take no part in training, in the choice of models or in the scorecard. An asset
    that did not trade in the last session is left out, without holding back the others.
    """
    if history.bars.empty:
        return []
    rows = forecast_rows(history, approved={}, min_share=0)
    return [row | {"range_model": CENTERED_OUTSIDE_UNIVERSE} for row in rows]


def outcome_rows(history: History, due: list[dict]) -> list[dict]:
    """Compare ended forecasts with what happened.

    Args:
        history: Prices from the oldest origin on.
        due: Rows from ``AssetForecastsRepository.due_without_outcome``, with ``symbol``.

    Returns:
        Rows of ``asset_forecast_outcomes``. A forecast whose price is missing or
        unreliable gets none.
    """
    realized = realized_targets(history)
    by_origin = realized.set_index([realized["symbol"].astype(str), "trade_date"])
    rows = []
    for forecast in due:
        key = (forecast["symbol"], pd.Timestamp(forecast["origin_date"]))
        if key not in by_origin.index:
            continue
        actual, horizon = by_origin.loc[key], forecast["horizon_sessions"]
        total = float(actual[Target.RANGE.column(horizon)])
        if np.isnan(total):
            continue
        variance = float(actual[Target.VOLATILITY.column(horizon)])
        rows.append(
            {
                "forecast_id": forecast["id"],
                "realized_return": total,
                "realized_volatility": float(np.sqrt(variance * _SESSIONS_PER_YEAR)),
                "relative_return": float(actual[Target.RELATIVE.column(horizon)]),
                "in_range": forecast["return_q10"] <= total <= forecast["return_q90"],
            }
        )
    return rows


def _percentile(values: np.ndarray) -> np.ndarray:
    """Position of each asset in the day, from 0 (lowest) to 100 (highest)."""
    ranks = pd.Series(values).rank(method="average").to_numpy() - 1
    return np.rint(100 * ranks / max(len(values) - 1, 1)).astype(int)
