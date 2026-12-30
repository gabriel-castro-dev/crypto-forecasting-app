"""Published rows, their later comparison and the daily jobs."""

import sys
from datetime import datetime, timezone
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest
from postgrest.exceptions import APIError

from app.ml.b3 import main as jobs
from app.ml.b3.history import History
from app.ml.b3.publication import (
    OutdatedPricesError,
    approved_models,
    forecast_rows,
    historical_rows,
    outcome_rows,
)
from app.ml.b3.targets import Target
from app.repositories.asset_forecasts_repository import (
    CENTERED,
    CENTERED_OUTSIDE_UNIVERSE,
)
from tests.ml.b3_synthetic import synthetic_history


@pytest.fixture(scope="module")
def history():
    return synthetic_history(sessions=400)


def _until(history: History, position: int) -> History:
    day = history.ibov.index[position]
    return History(
        history.bars[history.bars["trade_date"] <= day], history.ibov[history.ibov.index <= day]
    )


def test_without_approved_models_everything_is_marked_as_fallback(history):
    rows = forecast_rows(history, {})
    assert len(rows) == 24 * 3
    for row in rows:
        assert row["range_is_fallback"] and row["volatility_is_fallback"]
        assert row["relative_percentile"] is None and row["relative_model"] is None
        assert row["range_model"] == CENTERED
        assert row["return_q10"] < 0 == row["return_q50"] < row["return_q90"]
        assert row["target_date"] > row["origin_date"]


def test_approved_model_signs_only_its_own_target(history):
    rows = forecast_rows(history, {(Target.RANGE, 5): "scaled", (Target.RELATIVE, 21): "ridge"})
    by_horizon = {row["horizon_sessions"]: row for row in rows}
    assert by_horizon[5]["range_model"] == "scaled" and not by_horizon[5]["range_is_fallback"]
    assert by_horizon[21]["range_is_fallback"] and by_horizon[21]["relative_model"] == "ridge"
    assert by_horizon[63]["relative_percentile"] is None


def test_nothing_is_published_before_the_prices_arrive(history):
    last = history.ibov.index[-1]
    few = history.bars[(history.bars["trade_date"] < last) | (history.bars["symbol"] < "AAA05")]
    with pytest.raises(OutdatedPricesError):
        forecast_rows(History(few, history.ibov), {})


def test_an_asset_outside_the_universe_gets_only_the_historical_range(history):
    last = history.ibov.index[-1]
    held = history.bars[history.bars["symbol"].isin(["AAA03", "AAA04"])]
    # AAA04 não negociou no último pregão: fica sem faixa e não atrapalha AAA03.
    held = held[(held["symbol"] == "AAA03") | (held["trade_date"] < last)]
    rows = historical_rows(History(held, history.ibov))
    assert [(row["symbol"], row["horizon_sessions"]) for row in rows] == [
        ("AAA03", 5),
        ("AAA03", 21),
        ("AAA03", 63),
    ]
    assert {row["range_model"] for row in rows} == {CENTERED_OUTSIDE_UNIVERSE}
    assert all(row["range_is_fallback"] for row in rows)
    # A mesma faixa que o ativo teria dentro do universo.
    (inside,) = [
        r
        for r in forecast_rows(history, {})
        if (r["symbol"], r["horizon_sessions"]) == ("AAA03", 21)
    ]
    assert rows[1]["return_q10"] == pytest.approx(inside["return_q10"], abs=1e-6)


def test_new_assets_without_prices_get_no_range(history):
    assert historical_rows(History(pd.DataFrame(columns=["symbol"]), history.ibov)) == []
    recent = history.bars[
        (history.bars["symbol"] == "AAA03")
        & (history.bars["trade_date"] >= history.ibov.index[-100])
    ]
    assert historical_rows(History(recent, history.ibov)) == []


def test_ended_forecast_is_compared_with_what_happened(history):
    origin, end = history.ibov.index[380], history.ibov.index[385]
    published = [
        row for row in forecast_rows(_until(history, 380), {}) if row["horizon_sessions"] == 5
    ]
    due = [{"id": i, **row} for i, row in enumerate(published)]
    outcomes = outcome_rows(_until(history, 385), due)

    assert len(outcomes) == len(due)
    prices = history.bars[history.bars["symbol"] == due[0]["symbol"]].set_index("trade_date")
    expected = np.log(prices["adj_close"][end] / prices["adj_close"][origin])
    assert np.isclose(outcomes[0]["realized_return"], expected, atol=1e-5)
    assert outcomes[0]["in_range"] == (due[0]["return_q10"] <= expected <= due[0]["return_q90"])
    assert outcome_rows(_until(history, 384), due) == []


def test_only_approved_decisions_reach_production():
    cycle = {
        "decisions": [
            {"target": "range", "horizon": 5, "model": "scaled"},
            {"target": "range", "horizon": 21, "model": None, "candidate": "scaled"},
        ]
    }
    assert approved_models(cycle) == {(Target.RANGE, 5): "scaled"}


@pytest.mark.parametrize("job", ["b3-forecast", "b3-evaluate"])
@pytest.mark.parametrize(("code", "expected"), [("PGRST205", 0), ("42501", 1)])
def test_missing_migration_ends_quietly_and_other_errors_do_not(monkeypatch, job, code, expected):
    repo = MagicMock()
    error = APIError({"code": code, "message": "x", "hint": None, "details": None})
    repo.return_value.scorecard.side_effect = error
    monkeypatch.setattr(jobs, "AssetForecastsRepository", repo)
    monkeypatch.setattr(jobs, "setup_logging", lambda: None)
    monkeypatch.setattr(sys, "argv", ["main", job])
    assert jobs.main() == expected


def test_forecast_job_writes_the_rows_of_the_last_session(monkeypatch, history):
    """From stored bars to inserted rows, with the database replaced."""
    now = datetime(2023, 7, 18, 10, tzinfo=timezone.utc)
    last = pd.Timestamp(jobs.closed_sessions(now)[-1])
    shift = last - history.ibov.index[-1]
    moved = History(
        history.bars.assign(trade_date=history.bars["trade_date"] + shift),
        history.ibov.set_axis(history.ibov.index + shift),
    )
    repo = MagicMock()
    assets = [
        {"id": i, "symbol": symbol, "asset_class": "stock"}
        for i, symbol in enumerate(sorted(set(moved.bars["symbol"])))
    ]
    monkeypatch.setattr(jobs, "AssetForecastsRepository", lambda: repo)
    universe, held = assets[:20], assets[20:]
    monkeypatch.setattr(
        jobs,
        "AssetsRepository",
        lambda: MagicMock(
            list_forecast_universe=lambda _: universe,
            list_priced_outside_universe=lambda _: held,
        ),
    )

    def load(assets, *_):
        symbols = {asset["symbol"] for asset in assets}
        return History(moved.bars[moved.bars["symbol"].isin(symbols)], moved.ibov)

    monkeypatch.setattr(jobs, "load_history", load)
    monkeypatch.setattr(jobs, "approved_models", lambda _: {})

    jobs.publish_forecasts(now)

    (version, rows), (same_version, others) = [call.args for call in repo.publish.call_args_list]
    assert version["model_version"].startswith("b3-20230717-")
    assert len(rows) == 60
    assert "symbol" not in rows[0] and rows[-1]["asset_id"] == 19
    assert rows[0]["model_version"] == version["model_version"]
    # Os de fora do universo vão depois, na mesma rodada, sem entrar no primeiro grupo.
    assert same_version == version
    assert {row["asset_id"] for row in others} == {20, 21, 22, 23}
    assert {row["range_model"] for row in others} == {CENTERED_OUTSIDE_UNIVERSE}
    assert {row["range_model"] for row in rows} == {CENTERED}
