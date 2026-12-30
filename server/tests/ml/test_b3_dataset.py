"""Dataset of the B3 models: sessions, targets and no look-ahead."""

import numpy as np
import pandas as pd

from app.ml.b3.dataset import FEATURES, build_dataset, quantile_columns
from app.ml.b3.exclusions import without_unreliable
from app.ml.b3.history import History
from tests.ml.b3_synthetic import synthetic_history


def _row(dataset: pd.DataFrame, symbol: str, day: pd.Timestamp) -> pd.Series:
    return dataset[(dataset["symbol"] == symbol) & (dataset["trade_date"] == day)].iloc[0]


def test_targets_count_sessions_and_include_payouts():
    history = synthetic_history()
    bars = history.bars[history.bars["symbol"] == "AAA00"].set_index("trade_date")["adj_close"]
    origin, end = bars.index[300], bars.index[305]
    row = _row(build_dataset(history), "AAA00", origin)

    expected = np.log(bars[end] / bars[origin])
    assert np.isclose(row["target_return_5"], expected, atol=1e-5)
    market = np.log(history.ibov[end] / history.ibov[origin])
    assert np.isclose(row["target_relative_5"], expected - market, atol=1e-5)
    daily = np.diff(np.log(bars.iloc[300:306].to_numpy()))
    assert np.isclose(row["target_var_5"], np.mean(daily**2), rtol=1e-3)


def test_target_is_empty_until_the_horizon_is_reached():
    dataset = build_dataset(synthetic_history())
    last = dataset["session"].max()
    known = dataset.loc[dataset["target_return_21"].notna(), "session"]
    assert known.max() == last - 21


def test_features_and_baselines_ignore_later_prices():
    history = synthetic_history()
    cut = history.ibov.index[350]
    until = History(
        history.bars[history.bars["trade_date"] <= cut], history.ibov[history.ibov.index <= cut]
    )
    complete, truncated = build_dataset(history), build_dataset(until)
    complete = complete[complete["trade_date"] <= cut].reset_index(drop=True)
    columns = [*FEATURES, *(name for name in complete if name.startswith("base_"))]
    pd.testing.assert_frame_equal(complete[columns], truncated[columns])


def test_short_history_is_left_out():
    history = synthetic_history()
    recent = history.ibov.index[-100]
    newcomer = (history.bars["symbol"] == "AAA01") & (history.bars["trade_date"] < recent)
    dataset = build_dataset(History(history.bars[~newcomer], history.ibov))
    assert "AAA01" not in set(dataset["symbol"])
    assert "AAA02" in set(dataset["symbol"])


def test_known_errors_and_days_without_trades_are_dropped():
    def bar(symbol, asset_class, day, volume=100):
        return {
            "symbol": symbol,
            "asset_class": asset_class,
            "trade_date": pd.Timestamp(day),
            "volume": volume,
        }

    bars = pd.DataFrame(
        [
            bar("XPML11", "fii", "2026-01-16"),
            bar("XPML11", "fii", "2026-01-19"),
            bar("HGLG11", "fii", "2021-12-30"),
            bar("PETR4", "stock", "2021-12-30"),
            bar("PETR4", "stock", "2022-01-03", volume=0),
            bar("RECR11", "fii", "2025-11-05"),
        ]
    )
    kept = without_unreliable(bars)
    assert list(kept["symbol"] + " " + kept["trade_date"].astype(str)) == [
        "XPML11 2026-01-19",
        "PETR4 2021-12-30",
    ]


def test_a_past_rise_is_not_promised_again():
    """Um ativo que subiu sem parar tem a faixa em volta do preço de hoje, com a mesma largura."""
    history = synthetic_history()
    rose = history.bars["symbol"] == "AAA00"
    trend = np.exp(0.002 * history.bars.groupby("symbol").cumcount())
    prices = ["open", "high", "low", "close", "adj_close"]
    risen = history.bars.copy()
    risen.loc[rose, prices] = risen.loc[rose, prices].mul(trend[rose], axis=0)
    last = history.ibov.index[-1]
    columns = quantile_columns(63)
    before = _row(build_dataset(history), "AAA00", last)[columns].astype(float)
    after = _row(build_dataset(History(risen, history.ibov)), "AAA00", last)[columns].astype(float)
    np.testing.assert_allclose(after, before, atol=1e-5)
    assert after.iloc[0] < 0 == after.iloc[1] < after.iloc[2]
