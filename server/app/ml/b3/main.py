"""Daily B3 forecast jobs. Run after ``b3-daily``, in the ``crypto-ml`` image.

    python -m app.ml.b3.main b3-forecast   # publish forecasts from the last session
    python -m app.ml.b3.main b3-evaluate   # compare ended forecasts with reality

Exit code 0 on success, 1 on failure. While the migration that creates the tables
is not applied, both say so and end with 0: nothing is broken, it is just early.
"""

import argparse
import logging
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import yaml
from postgrest.exceptions import APIError

from app.market_data.calendar import HISTORY_START, closed_sessions
from app.market_data.models import Benchmark, Market
from app.ml.b3.history import History
from app.ml.b3.publication import (
    approved_models,
    forecast_rows,
    historical_rows,
    outcome_rows,
)
from app.repositories.asset_forecasts_repository import AssetForecastsRepository
from app.repositories.assets_repository import AssetsRepository
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.repositories.daily_bars_repository import DailyBarsRepository
from app.repositories.errors import is_missing_table
from config import setup_logging

logger = logging.getLogger(__name__)

CYCLE_FILE = Path(__file__).with_name("cycle.yml")
# Uma previsão sem preço até aqui (ativo suspenso ou retirado) deixa de ser procurada.
_MAX_WAIT = timedelta(days=30)
# As baselines olham 756 + 63 pregões para trás; só treino precisa do histórico inteiro.
_BASELINE_HISTORY = timedelta(days=1300)


def load_history(assets: list[dict], start: date, last_session: date) -> History:
    """Read the bars of ``assets`` and the Ibovespa from the database."""
    bars_repo = DailyBarsRepository()
    tables = [
        pd.DataFrame(bars_repo.history(asset["id"], start)).assign(
            symbol=asset["symbol"], asset_class=asset["asset_class"]
        )
        for asset in assets
    ]
    tables = [table for table in tables if "trade_date" in table]
    if not tables:  # ativos novos, ainda sem preço
        tables = [pd.DataFrame(columns=["symbol", "trade_date"])]
    bars = pd.concat(tables, ignore_index=True)
    bars["trade_date"] = pd.to_datetime(bars["trade_date"])
    points = pd.DataFrame(BenchmarksRepository().history(Benchmark.IBOV, start))
    ibov = points.set_index(pd.to_datetime(points["date"]))["value"]
    until = pd.Timestamp(last_session)
    return History(bars[bars["trade_date"] <= until], ibov[ibov.index <= until])


def publish_forecasts(now: datetime) -> None:
    """Publish the universe and, after it, the historical range of the other priced assets."""
    last_session = closed_sessions(now)[-1]
    forecasts = AssetForecastsRepository()
    assets_repo = AssetsRepository()
    assets = assets_repo.list_forecast_universe(Market.B3)
    cycle = yaml.safe_load(CYCLE_FILE.read_text(encoding="utf-8"))
    approved = approved_models(cycle)
    start = HISTORY_START if approved else last_session - _BASELINE_HISTORY
    rows = forecast_rows(load_history(assets, start, last_session), approved)

    git_sha = os.environ.get("GITHUB_SHA", "local")
    version = f"b3-{last_session:%Y%m%d}-{git_sha[:7]}"
    run = {
        "model_version": version,
        "market": Market.B3,
        "origin_date": last_session.isoformat(),
        "git_sha": git_sha,
        "metrics": cycle,
    }

    def publish(assets: list[dict], rows: list[dict]) -> None:
        ids = {asset["symbol"]: asset["id"] for asset in assets}
        forecasts.publish(
            run,
            [{"asset_id": ids[row.pop("symbol")], "model_version": version, **row} for row in rows],
        )

    publish(assets, rows)
    logger.info("%s previsões publicadas para %s (%s).", len(rows), last_session, version)

    others = assets_repo.list_priced_outside_universe(Market.B3)
    if others:
        started = last_session - _BASELINE_HISTORY
        rows = historical_rows(load_history(others, started, last_session))
        publish(others, rows)
        logger.info("%s faixas históricas de ativos fora do universo.", len(rows))


def evaluate_forecasts(now: datetime) -> None:
    last_session = closed_sessions(now)[-1]
    forecasts = AssetForecastsRepository()
    due = forecasts.due_without_outcome(last_session - _MAX_WAIT, last_session)
    if not due:
        logger.info("Nenhuma previsão vencida até %s sem comparação.", last_session)
        return
    wanted = {forecast["asset_id"] for forecast in due}
    assets = [a for a in AssetsRepository().list_active(Market.B3) if a["id"] in wanted]
    symbols = {asset["id"]: asset["symbol"] for asset in assets}
    start = min(date.fromisoformat(forecast["origin_date"]) for forecast in due)
    history = load_history(assets, start, last_session)
    rows = outcome_rows(
        history,
        [{**f, "symbol": symbols[f["asset_id"]]} for f in due if f["asset_id"] in symbols],
    )
    forecasts.record_outcomes(rows)
    logger.info("%s de %s previsões vencidas comparadas com o realizado.", len(rows), len(due))


_JOBS = {"b3-forecast": publish_forecasts, "b3-evaluate": evaluate_forecasts}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", choices=tuple(_JOBS))
    job = parser.parse_args().job
    setup_logging()
    try:
        # Primeiro, uma leitura simples: sem as tabelas, consultas com junção devolvem
        # outro erro, e nem vale a pena ler o histórico.
        AssetForecastsRepository().scorecard(Market.B3)
        _JOBS[job](datetime.now(timezone.utc))
    except APIError as error:
        if is_missing_table(error):
            logger.warning("%s: aplique a migration 20261230120000_asset_forecasts.sql.", job)
            return 0
        logger.exception("Job %s falhou.", job)
        return 1
    except Exception:
        logger.exception("Job %s falhou.", job)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
