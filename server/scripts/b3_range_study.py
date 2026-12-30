"""Measure the lower side of the historical range against simple alternatives.

    uv run --group ml python -m scripts.b3_range_study           # development folds
    uv run --group ml python -m scripts.b3_range_study --final   # chosen method, once

Protocol and results: section B3-2 of ``docs/ml/experiments.md``. Reads public prices
from ``.ml-cache``, downloaded on the first run.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from app.market_data.calendar import HISTORY_START
from app.market_data.http import build_http_client
from app.market_data.providers.bcb import BcbCdi
from app.ml.b3 import dataset as b3
from app.ml.b3.evaluation import split_periods
from app.ml.b3.history import load_research_history
from app.ml.b3.protocol import HORIZONS, QUANTILE_WINDOW, QUANTILES, SEED
from app.ml.b3.targets import Target, pinball
from app.portfolio.projection import Range, combine

_CACHE = Path(".ml-cache")
_WINDOWS = (252, 504, 1260)
_BLOCK = 126
_CURRENT = "atual"
_CHOSEN = "centro_zero"


def load_cdi() -> pd.Series:
    """Daily CDI as a logarithm, by date."""
    file = _CACHE / "cdi.csv"
    if not file.exists():
        with build_http_client() as client:
            points = BcbCdi(client).fetch_values(HISTORY_START)
        pd.Series({p.date: p.value for p in points}, name="value").rename_axis("date").to_csv(file)
    rates = pd.read_csv(file, parse_dates=["date"], index_col="date")["value"]
    return np.log1p(rates / 100)


def window_quantiles(
    frame: pd.DataFrame, price: pd.DataFrame, horizon: int, window: int
) -> np.ndarray:
    past = (price - price.shift(horizon)).rolling(window, min_periods=126)
    place = frame["session"].to_numpy(), price.columns.get_indexer(frame["symbol"].astype(str))
    return np.column_stack([past.quantile(q).to_numpy()[place] for q in QUANTILES])


def methods(folds: list, price: pd.DataFrame, horizon: int) -> tuple[pd.DataFrame, dict]:
    """Rows judged in every fold and, for each method, its three quantiles."""
    frame = pd.concat([test.assign(fold=i + 1) for i, (_, test) in enumerate(folds)])
    # Calculado aqui porque a coluna da baseline já é a do método adotado.
    current = window_quantiles(frame, price, horizon, QUANTILE_WINDOW)
    centered = current - current[:, [1]]
    ranges = {
        _CURRENT: current,
        **{f"janela_{w}": window_quantiles(frame, price, horizon, w) for w in _WINDOWS},
        "centro_zero": centered,
        "centro_cdi": centered + frame["cdi"].to_numpy()[:, None] * horizon,
    }
    scaled = []
    for train, test in folds:
        standard = train[f"target_return_{horizon}"] / np.sqrt(train[f"base_var_{horizon}"])
        scale = np.sqrt(test[f"base_var_{horizon}"].to_numpy(float))
        scaled.append(scale[:, None] * np.quantile(standard, QUANTILES))
    ranges["escala_ewma"] = np.concatenate(scaled)
    valid = np.all([np.isfinite(r).all(axis=1) for r in ranges.values()], axis=0)
    return frame[valid].reset_index(drop=True), {k: r[valid] for k, r in ranges.items()}


def block_interval(misses: pd.Series) -> tuple[float, float]:
    """95% interval of a share, resampling blocks of sessions; ``misses`` is by session."""
    rng = np.random.default_rng(SEED)
    values, size = misses.to_numpy(), len(misses)
    starts = rng.integers(0, size, (2000, size // _BLOCK))
    rows = (starts[:, :, None] + np.arange(_BLOCK)) % size
    low, high = np.quantile(values[rows].mean(axis=(1, 2)), [0.025, 0.975])
    return float(low), float(high)


def summarize(frame: pd.DataFrame, ranges: dict, horizon: int) -> pd.DataFrame:
    actual = frame[f"target_return_{horizon}"].to_numpy(float)
    cuts = {
        "tudo": np.ones(len(frame), bool),
        "subiu": (frame["year_return"] > 0.2).to_numpy(),
        "meio_alto": (ranges[_CURRENT][:, 1] > frame["cdi"] * horizon).to_numpy(),
        "bolsa_em_queda": (frame["market_year"] < 0).to_numpy(),
        "queda_depois": (frame[f"market_next_{horizon}"] < 0).to_numpy(),
        **{f"fold_{f}": (frame["fold"] == f).to_numpy() for f in sorted(frame["fold"].unique())},
        **{c: (frame["asset_class"] == c).to_numpy() for c in ("stock", "etf", "fii", "bdr")},
    }
    rows = []
    for name, predicted in ranges.items():
        below, above = actual < predicted[:, 0], actual > predicted[:, 2]
        loss = pinball(actual, predicted)
        for cut, chosen in cuts.items():
            by_session = pd.DataFrame(
                {"b": below[chosen], "a": above[chosen], "l": loss[chosen]}
            ).groupby(frame["session"].to_numpy()[chosen])
            daily = by_session.mean()
            row = {
                "h": horizon,
                "recorte": cut,
                "metodo": name,
                "abaixo": 100 * daily["b"].mean(),
                "acima": 100 * daily["a"].mean(),
                "pinball": 100 * daily["l"].mean(),
                "lim_baixo": 100 * float(np.median(predicted[chosen, 0])),
                "positivo": 100 * float(np.mean(predicted[chosen, 0] > 0)),
                "sessoes": len(daily),
            }
            if cut in ("tudo", "subiu"):
                low, high = block_interval(daily["b"])
                row |= {"ic_de": 100 * low, "ic_ate": 100 * high}
            rows.append(row)
    return pd.DataFrame(rows)


def portfolios(frame: pd.DataFrame, ranges: dict, price: pd.DataFrame, horizon: int):
    """Real prices, invented weights: is the combined range right as often as its parts?"""
    rng = np.random.default_rng(SEED)
    actual = frame[f"target_return_{horizon}"].to_numpy(float)
    level = np.exp(price)
    rows = []
    for session in np.sort(frame["session"].unique())[::21]:
        for asset_class, count in (("stock", 8), ("fii", 5)):
            here = np.flatnonzero(
                (frame["session"] == session) & (frame["asset_class"] == asset_class)
            )
            if len(here) < 2 * count:
                continue
            for _ in range(20):
                chosen = rng.choice(here, count, replace=False)
                weights = 1000 * rng.dirichlet(np.ones(count))
                past = level.iloc[session - 260 : session + 1]
                prices = {i: list(past[frame["symbol"][i]].dropna().items()) for i in chosen}
                ended = weights @ np.exp(actual[chosen])
                for name, predicted in ranges.items():
                    parts = {
                        i: Range(*(w * np.exp(predicted[i])))
                        for i, w in zip(chosen, weights, strict=True)
                    }
                    whole = combine(parts, prices)
                    rows.append(
                        {
                            "carteira": asset_class,
                            "metodo": name,
                            "session": session,
                            "abaixo": 100.0 * (ended < whole.lower),
                            "acima": 100.0 * (ended > whole.upper),
                            "lim_baixo": whole.lower / 10 - 100,
                            "positivo": 100.0 * (whole.lower > 1000),
                        }
                    )
    return (
        pd.DataFrame(rows)
        .groupby(["carteira", "metodo"], sort=False)
        .agg(
            abaixo=("abaixo", "mean"),
            acima=("acima", "mean"),
            lim_baixo=("lim_baixo", "median"),
            positivo=("positivo", "mean"),
            datas=("session", "nunique"),
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true", help="open the final period")
    final = parser.parse_args().final
    history = load_research_history(_CACHE)
    data = b3.build_dataset(history)
    keep = ["symbol", "session", "trade_date", "asset_class"]
    keep += [c for c in data if c.startswith(("base_", "target_return"))]
    data = data[keep]
    _, wide = b3._by_session(history)
    price, _, index_price = b3._log_prices(wide, history.ibov)
    cdi = load_cdi().reindex(price.index, method="ffill")
    session = data["session"].to_numpy()
    place = session, price.columns.get_indexer(data["symbol"].astype(str))
    data["cdi"] = cdi.to_numpy()[session]
    data["year_return"] = (price - price.shift(252)).to_numpy()[place]
    data["market_year"] = (index_price - index_price.shift(252)).to_numpy()[session]
    pd.set_option("display.width", 200, "display.max_rows", 500)
    results = []
    for horizon in HORIZONS:
        data[f"market_next_{horizon}"] = (index_price.shift(-horizon) - index_price).to_numpy()[
            session
        ]
        last, folds = split_periods(data, Target.RANGE, horizon)
        frame, ranges = methods([last] if final else folds, price, horizon)
        if final:
            ranges = {name: ranges[name] for name in (_CURRENT, _CHOSEN)}
        results.append(summarize(frame, ranges, horizon))
        if horizon == 63:
            print(f"Janela atual: {QUANTILE_WINDOW}. Linhas: {len(frame)}.")
            print(portfolios(frame, ranges, price, horizon).round(1), "\n")
    table = pd.concat(results)
    name = "range_study_final.csv" if final else "range_study.csv"
    table.to_csv(_CACHE / name, index=False)
    for (horizon, cut), rows in table.groupby(["h", "recorte"], sort=False):
        print(f"\n{horizon} sessões · {cut}")
        print(rows.drop(columns=["h", "recorte"]).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
