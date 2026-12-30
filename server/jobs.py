"""CLI dispatcher for the scheduled ingestion jobs."""

import logging
import sys
from collections.abc import Callable
from dataclasses import asdict
from datetime import datetime, timezone

from postgrest.exceptions import APIError

from app.ingestion.b3_daily import ingest_bars, ingest_benchmark
from app.ingestion.b3_universe import refresh_universe
from app.ingestion.klines import ingest_klines
from app.ingestion.simulated_orders import settle_simulations
from app.ingestion.tickers import ingest_orderbook_tickers, ingest_ticker_24hr
from app.market_data.http import build_http_client
from app.market_data.models import Benchmark, Market
from app.market_data.providers.bcb import BcbCdi
from app.market_data.providers.brapi import BrapiCatalog
from app.market_data.providers.yahoo import YahooDailyBars, YahooIbovespa
from app.repositories.assets_repository import AssetsRepository
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.repositories.daily_bars_repository import DailyBarsRepository
from app.repositories.errors import is_missing_table
from app.repositories.ingestion_runs_repository import IngestionRunsRepository
from app.repositories.klines_repository import KlinesRepository
from app.repositories.simulations_repository import SimulationsRepository
from app.repositories.tickers_repository import TickersRepository
from app.services.binance_market_data_service import BinanceMarketService
from config import setup_logging

logger = logging.getLogger(__name__)

# 1d primeiro: klines_1d é permanente e guarda o target do ML.
_DAILY_INTERVALS = ("1d", "1h", "15m")


class IncompleteJobError(Exception):
    """The job ran to the end, but part of it failed."""


def _run_five_minutes() -> None:
    ingest_orderbook_tickers(BinanceMarketService(), TickersRepository())


def _run_hourly() -> None:
    ingest_ticker_24hr(BinanceMarketService(), TickersRepository())


def _settle_simulations(market: Market, read_bars, **sources) -> str | None:
    """Execute simulated orders with the prices just stored.

    Returns:
        What went wrong, or ``None``. Nobody's prices depend on it, so it never raises.
    """
    try:
        report = settle_simulations(
            market,
            SimulationsRepository(),
            AssetsRepository(),
            read_bars,
            datetime.now(timezone.utc),
            **sources,
        )
    except Exception as error:
        if isinstance(error, APIError) and is_missing_table(error):
            logger.warning("Simulação ainda sem tabelas no banco: %s.", error.code)
            return None
        logger.error("Simulação %s falhou: %s.", market, type(error).__name__)
        return f"simulação: {type(error).__name__}"
    return f"simulação: {report.failed} carteiras" if report.failed else None


def _run_daily() -> None:
    """Ingest every kline interval, isolating failures, then execute simulated orders."""
    market_service, klines_repo = BinanceMarketService(), KlinesRepository()
    failed: list[str] = []
    for interval in _DAILY_INTERVALS:
        try:
            ingest_klines(market_service, klines_repo, interval)
        except Exception:
            logger.exception("Ingestão de klines %s falhou.", interval)
            failed.append(interval)
    # Só no log: falhar aqui pararia as features e as previsões, que dependem deste job. O
    # que ficou para trás executa no dia seguinte, com o preço do dia certo.
    _settle_simulations(Market.CRYPTO, klines_repo.daily_bars)
    if failed:
        raise IncompleteJobError(", ".join(failed))


def _run_b3_universe() -> None:
    started_at = datetime.now(timezone.utc)
    with build_http_client() as client:
        details = refresh_universe(
            BrapiCatalog(client), YahooDailyBars(client), AssetsRepository(), started_at.date()
        )
    IngestionRunsRepository().record(
        "b3-universe", started_at, datetime.now(timezone.utc), details=details
    )


def _activate_held_assets() -> None:
    """Include what people hold in the collection; prices do not stop if this fails."""
    try:
        logger.info(
            "%s ativos de carteiras passam a ter preço.", AssetsRepository().activate_held()
        )
    except APIError as error:
        logger.warning("Ativos de carteiras não incluídos (%s): %s", error.code, error.message)


def _run_b3_daily() -> None:
    """Prices, benchmarks and simulated orders; one part failing does not stop the others."""
    started_at = datetime.now(timezone.utc)
    problems: list[str] = []
    _activate_held_assets()
    with build_http_client() as client:
        report = ingest_bars(
            YahooDailyBars(client), AssetsRepository(), DailyBarsRepository(), started_at
        )
        rows = report.rows
        if not report.is_acceptable:
            problems.append(
                f"preços: {len(report.failed)} falhas e {len(report.stale)} atrasados "
                f"em {report.assets} ativos"
            )
        benchmarks = {Benchmark.CDI: BcbCdi(client), Benchmark.IBOV: YahooIbovespa(client)}
        for code, provider in benchmarks.items():
            try:
                rows += ingest_benchmark(code, provider, BenchmarksRepository(), started_at)
            except Exception as error:
                logger.exception("%s falhou.", code)
                problems.append(f"{code}: {type(error).__name__}")
        problem = _settle_simulations(
            Market.B3,
            lambda asset_id, _symbol, start: DailyBarsRepository().session_bars(asset_id, start),
            splits_source=YahooDailyBars(client),
        )
        if problem:
            problems.append(problem)
    IngestionRunsRepository().record(
        "b3-daily",
        started_at,
        datetime.now(timezone.utc),
        rows_written=rows,
        details=asdict(report),
        error="; ".join(problems) or None,
    )
    if problems:
        raise IncompleteJobError("; ".join(problems))


_JOBS: dict[str, Callable[[], None]] = {
    "five-minutes": _run_five_minutes,
    "hourly": _run_hourly,
    "daily": _run_daily,
    "b3-universe": _run_b3_universe,
    "b3-daily": _run_b3_daily,
}


def main() -> int:
    """Run the scheduled ingestion job named by the CLI argument.

    Supported job types:
    - 'five-minutes': persist order book tickers.
    - 'hourly': persist 24-hour ticker summaries.
    - 'daily': persist klines for the 1d, 1h, and 15m timeframes. One failing
      timeframe does not stop the others, but still yields exit code 1.
    - 'b3-universe': choose which B3 assets are followed (quarterly).
    - 'b3-daily': bring B3 prices, CDI and Ibovespa up to the last session.

    Returns:
        Process exit code: 0 on success, 1 on failure, 2 on unknown job.
    """
    job_type = sys.argv[1] if len(sys.argv) > 1 else "hourly"
    if job_type not in _JOBS:
        logger.error("Job desconhecido: %s. Opções: %s", job_type, tuple(_JOBS))
        return 2
    try:
        setup_logging()
        _JOBS[job_type]()
    except IncompleteJobError as error:
        logger.error("Job %s incompleto: %s.", job_type, error)
        return 1
    except Exception:
        logger.exception("Job %s falhou.", job_type)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
