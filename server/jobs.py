"""CLI dispatcher for the scheduled ingestion jobs."""

import logging
import sys
from collections.abc import Callable
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from postgrest.exceptions import APIError

from app.ingestion.b3_daily import ingest_bars, ingest_benchmark
from app.ingestion.b3_events import ingest_events
from app.ingestion.b3_registry import refresh_registry
from app.ingestion.b3_universe import refresh_universe
from app.ingestion.funds import ingest_funds
from app.ingestion.klines import ingest_klines
from app.ingestion.simulated_orders import BarsReader, settle_simulations
from app.ingestion.tickers import ingest_orderbook_tickers, ingest_ticker_24hr
from app.market_data.calendar import session_closes
from app.market_data.http import build_http_client
from app.market_data.models import Benchmark, Market, Split
from app.market_data.providers.b3 import B3Registry
from app.market_data.providers.bcb import BcbCdi
from app.market_data.providers.brapi import BrapiCatalog
from app.market_data.providers.cvm import CvmPayoutNotices
from app.market_data.providers.cvm_funds import CvmFunds
from app.market_data.providers.fnet import FnetPayoutNotices
from app.market_data.providers.yahoo import YahooDailyBars, YahooIbovespa
from app.news.collect import collect_news
from app.news.matching import AssetMatcher
from app.news.models import AssetKey
from app.news.rescue import HeadlineRescue
from app.news.sources import all_sources, company_names, topic_rules
from app.repositories.assets_repository import AssetsRepository
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.repositories.corporate_events_repository import CorporateEventsRepository
from app.repositories.daily_bars_repository import DailyBarsRepository
from app.repositories.errors import is_missing_column, is_missing_table
from app.repositories.fund_quotes_repository import FundQuotesRepository
from app.repositories.ingestion_runs_repository import IngestionRunsRepository
from app.repositories.klines_repository import KlinesRepository
from app.repositories.market_sessions_repository import MarketSessionsRepository
from app.repositories.news_repository import NewsRepository
from app.repositories.simulations_repository import SimulationsRepository
from app.repositories.splits_repository import SplitsRepository
from app.repositories.symbols_repository import SymbolsRepository
from app.repositories.tickers_repository import TickersRepository
from app.services.binance_market_data_service import BinanceMarketService
from app.services.payouts_service import PayoutsService
from config import get_settings, setup_logging

logger = logging.getLogger(__name__)

# 1d primeiro: klines_1d é permanente e guarda o target do ML.
_DAILY_INTERVALS = ("1d", "1h", "15m")
# Avisos lidos na primeira coleta de proventos, ou depois de muito tempo sem uma coleta
# completa; o que veio antes já está na lista da B3.
_MAX_EVENTS_PERIOD = timedelta(days=45)

# Desdobramentos vistos nas últimas coletas; o que já entrou na simulação não entra de novo.
_SPLITS_WINDOW = timedelta(days=30)


class IncompleteJobError(Exception):
    """The job ran to the end, but part of it failed."""


def _run_hourly() -> None:
    """Ingest the 24-hour summaries and the order book, isolating failures."""
    market_service, tickers_repo = BinanceMarketService(), TickersRepository()
    failed: list[str] = []
    for name, ingest in (
        ("ticker 24h", ingest_ticker_24hr),
        ("livro de ofertas", ingest_orderbook_tickers),
    ):
        try:
            ingest(market_service, tickers_repo)
        except Exception:
            logger.exception("Ingestão de %s falhou.", name)
            failed.append(name)
    if failed:
        raise IncompleteJobError(", ".join(failed))


def _settle_simulations(
    market: Market, read_bars: BarsReader, sources: Callable[[], dict] = dict
) -> str | None:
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
            **sources(),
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
    assets_repo = AssetsRepository()
    with build_http_client() as client:
        details = refresh_universe(
            BrapiCatalog(client), YahooDailyBars(client), assets_repo, started_at.date()
        )
        # Setor e ISIN mudam raramente: uma vez por trimestre basta. Falha não desfaz o universo.
        details["registry_failed"] = refresh_registry(
            B3Registry(client), assets_repo, assets_repo.list_active(Market.B3)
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


def _recent_splits(now: datetime, found_now: list[dict]) -> dict[int, list[Split]]:
    """Splits by asset. The last runs are read too, in case one stopped before using its own."""
    earlier = IngestionRunsRepository().splits_since(now - _SPLITS_WINDOW)
    splits: dict[int, set[Split]] = {}
    for row in [*earlier, *found_now]:
        split = Split(date.fromisoformat(row["ex_date"]), Decimal(row["ratio"]))
        splits.setdefault(row["asset_id"], set()).add(split)
    return {
        asset_id: sorted(found, key=lambda split: split.ex_date)
        for asset_id, found in splits.items()
    }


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
            lambda: {
                "splits": _recent_splits(started_at, report.splits),
                "payouts_source": PayoutsService(CorporateEventsRepository()),
            },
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


def _run_b3_events() -> None:
    """Session calendar, registry data of new assets, then payouts and splits."""
    started_at = datetime.now(timezone.utc)
    assets_repo, runs_repo = AssetsRepository(), IngestionRunsRepository()
    try:
        MarketSessionsRepository().sync(Market.B3, session_closes())
    except APIError as error:
        if not is_missing_table(error):
            raise
        logger.warning(
            "Nenhum provento coletado: falta aplicar a migration "
            "20261230090000_b3_corporate_events_and_sessions.sql (%s).",
            error.message,
        )
        return
    last_success = runs_repo.last_success("b3-events")
    oldest = started_at - _MAX_EVENTS_PERIOD
    since = max(last_success or oldest, oldest).date()
    with build_http_client() as client, build_http_client(keep_alive=False) as cvm_client:
        registry = B3Registry(client)
        new_assets = [a for a in assets_repo.list_active(Market.B3) if a["isin"] is None]
        registry_failed = refresh_registry(registry, assets_repo, new_assets)
        report = ingest_events(
            registry,
            [
                CvmPayoutNotices(cvm_client, assets_repo.list_issuers(Market.B3)),
                FnetPayoutNotices(client),
            ],
            assets_repo,
            CorporateEventsRepository(),
            SplitsRepository(),
            since,
            started_at.date(),
        )
    runs_repo.record(
        "b3-events",
        started_at,
        datetime.now(timezone.utc),
        rows_written=report.written,
        details=asdict(report) | {"registry_failed": registry_failed},
        error="; ".join(report.problems) or None,
    )
    if report.problems:
        raise IncompleteJobError("; ".join(report.problems))


def _followed_assets() -> list[tuple[AssetKey, str | None]]:
    stocks = AssetsRepository().list_followed(Market.B3)
    coins = SymbolsRepository().list_symbols(tracked=True)
    return [(AssetKey(Market.B3, row["symbol"]), row["cnpj"]) for row in stocks] + [
        (AssetKey(Market.CRYPTO, row["symbol"]), None) for row in coins
    ]


def _headline_rescue() -> HeadlineRescue:
    """The AI model that looks again at what the rules leave out, when turned on."""
    settings = get_settings()
    if not settings.NEWS_AI_RESCUE:
        return HeadlineRescue()
    if not settings.ANTHROPIC_API_KEY:
        logger.warning("NEWS_AI_RESCUE ligado sem ANTHROPIC_API_KEY: valem só as regras.")
        return HeadlineRescue()
    # Só aqui: os outros jobs não precisam da biblioteca.
    from app.clients.claude_client import ClaudeClient

    return HeadlineRescue(ClaudeClient(settings.ANTHROPIC_API_KEY, settings.NEWS_AI_MODEL))


def _run_news() -> None:
    """Headlines and official documents of the followed assets, from every enabled source."""
    started_at = datetime.now(timezone.utc)
    try:
        matcher = AssetMatcher(_followed_assets(), company_names(), topic_rules())
        with build_http_client() as client:
            # Nenhuma fonte redireciona: seguir levaria o job a um endereço fora da lista.
            client.follow_redirects = False
            providers = [source.build(client) for source in all_sources() if source.enabled]
            report = collect_news(
                providers, matcher, NewsRepository(), started_at, _headline_rescue()
            )
    except APIError as error:
        if not (is_missing_table(error) or is_missing_column(error)):
            raise
        logger.warning(
            "Nenhuma notícia coletada: falta aplicar as migrations de supabase/migrations/ até "
            "20261230150000_news.sql (%s).",
            error.message,
        )
        return
    IngestionRunsRepository().record(
        "news",
        started_at,
        datetime.now(timezone.utc),
        rows_written=report.added,
        details=asdict(report),
        error="; ".join(report.problems) or None,
    )
    if report.problems:
        raise IncompleteJobError("; ".join(report.problems))


def _run_funds() -> None:
    """Registry of investment funds, then the quotas of the ones people have."""
    started_at = datetime.now(timezone.utc)
    runs_repo = IngestionRunsRepository()
    last_success = runs_repo.last_success("funds")
    try:
        with build_http_client() as client:
            report = ingest_funds(
                CvmFunds(client),
                FundQuotesRepository(),
                started_at.date(),
                last_success and last_success.date(),
            )
    except APIError as error:
        if not is_missing_table(error):
            raise
        logger.warning(
            "Nenhuma cota de fundo coletada: falta aplicar a migration "
            "20261230190000_funds.sql (%s).",
            error.message,
        )
        return
    runs_repo.record(
        "funds",
        started_at,
        datetime.now(timezone.utc),
        rows_written=report.registry_written + report.quotes_written,
        details=asdict(report),
        error="; ".join(report.problems) or None,
    )
    if report.problems:
        raise IncompleteJobError("; ".join(report.problems))


_JOBS: dict[str, Callable[[], None]] = {
    "hourly": _run_hourly,
    "daily": _run_daily,
    "b3-universe": _run_b3_universe,
    "b3-daily": _run_b3_daily,
    "b3-events": _run_b3_events,
    "news": _run_news,
    "funds": _run_funds,
}


def main() -> int:
    """Run the scheduled ingestion job named by the CLI argument.

    Supported job types:
    - 'hourly': persist 24-hour ticker summaries and order book tickers. One failing
      does not stop the other, but still yields exit code 1.
    - 'daily': persist klines for the 1d, 1h, and 15m timeframes. One failing
      timeframe does not stop the others, but still yields exit code 1.
    - 'b3-universe': choose which B3 assets are followed (quarterly).
    - 'b3-daily': bring B3 prices, CDI and Ibovespa up to the last session.
    - 'b3-events': bring B3 payouts, splits, session calendar and registry data up to date.
      Without its tables yet, warns and exits 0.
    - 'news': bring headlines and official documents up to date. Without its tables yet,
      warns and exits 0.
    - 'funds': bring the fund registry and the quotas of the funds people have up to date.
      Without its tables yet, warns and exits 0.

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
    except APIError as error:
        if is_missing_table(error):
            logger.error(
                "Job %s parou: falta uma tabela no banco (%s). Aplique as migrations de "
                "supabase/migrations/ e rode de novo.",
                job_type,
                error.message,
            )
        else:
            logger.exception("Job %s falhou.", job_type)
        return 1
    except Exception:
        logger.exception("Job %s falhou.", job_type)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
