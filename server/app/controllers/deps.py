"""Shared FastAPI dependencies: auth, RLS-scoped Supabase client, repositories."""

import logging
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client, ClientOptions, create_client

from app.auth.verifier import TokenError, UserClaims, get_verifier
from app.market_data.http import build_http_client
from app.market_data.providers.bcb import BcbDollar
from app.market_data.providers.yahoo import YahooQuotes
from app.portfolio.off_exchange import OffExchangeClass
from app.repositories.asset_forecasts_repository import AssetForecastsRepository
from app.repositories.asset_summaries_repository import AssetSummariesRepository
from app.repositories.assets_repository import AssetsRepository
from app.repositories.benchmarks_repository import BenchmarksRepository
from app.repositories.corporate_events_repository import CorporateEventsRepository
from app.repositories.daily_bars_repository import DailyBarsRepository
from app.repositories.features_repository import FeaturesRepository
from app.repositories.fixed_income_repository import FixedIncomeRepository
from app.repositories.forecast_repository import ForecastRepository
from app.repositories.freshness_repository import FreshnessRepository
from app.repositories.fund_quotes_repository import FundQuotesRepository
from app.repositories.funds_repository import FundsRepository
from app.repositories.klines_repository import KlinesRepository
from app.repositories.market_sessions_repository import MarketSessionsRepository
from app.repositories.news_repository import NewsRepository
from app.repositories.notifications_repository import NotificationsRepository
from app.repositories.orders_repository import OrdersRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.repositories.preferences_repository import PreferencesRepository
from app.repositories.splits_repository import SplitsRepository
from app.repositories.symbols_repository import SymbolsRepository
from app.repositories.tickers_repository import TickersRepository
from app.services.account_service import AccountService
from app.services.asset_catalog import AssetCatalog
from app.services.asset_forecasts import AssetForecasts
from app.services.asset_indicators import AssetIndicators
from app.services.current_quotes import CurrentQuotes
from app.services.firebase_identity import FirebaseIdentityService
from app.services.fixed_income_service import FixedIncomeService
from app.services.funds_service import FundsService
from app.services.live_quotes import LiveQuotes
from app.services.market_session_service import MarketSessionService
from app.services.news_service import NewsService
from app.services.notifications_service import NotificationsService
from app.services.official_dollar import OfficialDollar
from app.services.orders_service import OrdersService
from app.services.payouts_service import PayoutsService
from app.services.portfolio_import_service import PortfolioImportService
from app.services.portfolio_service import PortfolioService
from app.services.previous_closes import PreviousCloses
from app.services.quotes import Quotes
from app.services.simulated_accounts import SimulatedAccounts
from app.services.wealth_reading import OffExchangeBooks
from app.services.wealth_service import WealthService
from config import get_settings

logger = logging.getLogger(__name__)

_bearer = HTTPBearer(auto_error=False)  # auto_error=False -> controlamos o formato do 401
_BearerDep = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_claims(credentials: _BearerDep) -> UserClaims:
    """Validate the bearer token locally and return the user claims (401 otherwise)."""
    if credentials is None:
        raise _unauthorized("Not authenticated")
    try:
        return get_verifier().verify(credentials.credentials)
    except TokenError as error:
        # O cliente recebe só a mensagem genérica; o motivo fica no log do servidor.
        logger.warning("Token recusado: %s", error)
        raise _unauthorized("Invalid or expired token") from None


CurrentClaimsDep = Annotated[UserClaims, Depends(get_claims)]


def get_rls_supabase(credentials: _BearerDep, _claims: CurrentClaimsDep) -> Client:
    """Per-request client carrying the USER JWT so PostgREST enforces RLS.

    Built on SUPABASE_PUBLISHABLE_KEY (apikey header); the Authorization
    header set here is preserved by supabase-py v2 and makes PostgREST
    run the query as the `authenticated` role.
    """
    settings = get_settings()
    options = ClientOptions(
        headers={"Authorization": f"Bearer {credentials.credentials}"},
        auto_refresh_token=False,
        persist_session=False,
    )
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_PUBLISHABLE_KEY, options)


SupabaseDep = Annotated[Client, Depends(get_rls_supabase)]


def get_klines_repo(supabase: SupabaseDep) -> KlinesRepository:
    return KlinesRepository(supabase=supabase)


def get_features_repo(supabase: SupabaseDep) -> FeaturesRepository:
    return FeaturesRepository(supabase=supabase)


def get_symbols_repo(supabase: SupabaseDep) -> SymbolsRepository:
    return SymbolsRepository(supabase=supabase)


def get_tickers_repo(supabase: SupabaseDep) -> TickersRepository:
    return TickersRepository(supabase=supabase)


def get_forecast_repo(supabase: SupabaseDep) -> ForecastRepository:
    return ForecastRepository(supabase=supabase)


def get_freshness_repo(supabase: SupabaseDep) -> FreshnessRepository:
    return FreshnessRepository(supabase=supabase)


def get_market_sessions_repo(supabase: SupabaseDep) -> MarketSessionsRepository:
    return MarketSessionsRepository(supabase=supabase)


def get_asset_catalog(supabase: SupabaseDep) -> AssetCatalog:
    return AssetCatalog(
        assets=AssetsRepository(supabase=supabase),
        bars=DailyBarsRepository(supabase=supabase),
        symbols=SymbolsRepository(supabase=supabase),
        klines=KlinesRepository(supabase=supabase),
    )


def get_splits_repo(supabase: SupabaseDep) -> SplitsRepository:
    return SplitsRepository(supabase=supabase)


def get_payouts_service(supabase: SupabaseDep) -> PayoutsService:
    return PayoutsService(CorporateEventsRepository(supabase=supabase))


def get_asset_forecasts(supabase: SupabaseDep) -> AssetForecasts:
    return AssetForecasts(AssetForecastsRepository(supabase=supabase))


def get_asset_summaries_repo(supabase: SupabaseDep) -> AssetSummariesRepository:
    return AssetSummariesRepository(supabase=supabase)


AssetCatalogDep = Annotated[AssetCatalog, Depends(get_asset_catalog)]


def get_benchmarks_repo(supabase: SupabaseDep) -> BenchmarksRepository:
    return BenchmarksRepository(supabase=supabase)


def get_asset_indicators(supabase: SupabaseDep, catalog: AssetCatalogDep) -> AssetIndicators:
    return AssetIndicators(catalog, BenchmarksRepository(supabase=supabase))


def get_news_service(supabase: SupabaseDep, catalog: AssetCatalogDep) -> NewsService:
    return NewsService(
        news=NewsRepository(supabase=supabase),
        catalog=catalog,
        bars=DailyBarsRepository(supabase=supabase),
        benchmarks=BenchmarksRepository(supabase=supabase),
    )


def get_firebase_identity(_claims: CurrentClaimsDep) -> FirebaseIdentityService:
    """Firebase identity operations, scoped by the caller's claims.sub."""
    return FirebaseIdentityService()


def get_preferences_repo(_claims: CurrentClaimsDep) -> PreferencesRepository:
    """Firestore-backed repository. Scoping is done by the caller's claims.sub.

    Firestore is reached with the Admin SDK, which bypasses security rules:
    the token check above is the authorization boundary.
    """
    return PreferencesRepository()


KlinesRepoDep = Annotated[KlinesRepository, Depends(get_klines_repo)]
FeaturesRepoDep = Annotated[FeaturesRepository, Depends(get_features_repo)]
SymbolsRepoDep = Annotated[SymbolsRepository, Depends(get_symbols_repo)]
TickersRepoDep = Annotated[TickersRepository, Depends(get_tickers_repo)]
ForecastRepoDep = Annotated[ForecastRepository, Depends(get_forecast_repo)]
FreshnessRepoDep = Annotated[FreshnessRepository, Depends(get_freshness_repo)]
MarketSessionsRepoDep = Annotated[MarketSessionsRepository, Depends(get_market_sessions_repo)]
PayoutsServiceDep = Annotated[PayoutsService, Depends(get_payouts_service)]
SplitsRepoDep = Annotated[SplitsRepository, Depends(get_splits_repo)]
AssetForecastsDep = Annotated[AssetForecasts, Depends(get_asset_forecasts)]
AssetIndicatorsDep = Annotated[AssetIndicators, Depends(get_asset_indicators)]
AssetSummariesRepoDep = Annotated[AssetSummariesRepository, Depends(get_asset_summaries_repo)]
NewsServiceDep = Annotated[NewsService, Depends(get_news_service)]
BenchmarksRepoDep = Annotated[BenchmarksRepository, Depends(get_benchmarks_repo)]
PreferencesRepoDep = Annotated[PreferencesRepository, Depends(get_preferences_repo)]
FirebaseIdentityDep = Annotated[FirebaseIdentityService, Depends(get_firebase_identity)]


# Uma cópia em memória por processo: os preços são os mesmos para todos.
@lru_cache(maxsize=1)
def get_live_quotes() -> LiveQuotes | None:
    """Prices of the day, only when the server is configured to show them (ADR-0015)."""
    if not get_settings().B3_PRICES_OF_THE_DAY:
        return None
    return LiveQuotes(YahooQuotes(build_http_client(timeout=4)))


@lru_cache(maxsize=1)
def get_previous_closes() -> PreviousCloses:
    return PreviousCloses(YahooQuotes(build_http_client(timeout=4)))


@lru_cache(maxsize=1)
def get_official_dollar() -> OfficialDollar:
    return OfficialDollar(BcbDollar(build_http_client(timeout=4), attempts=1))


LiveQuotesDep = Annotated[LiveQuotes | None, Depends(get_live_quotes)]
PreviousClosesDep = Annotated[PreviousCloses, Depends(get_previous_closes)]


def get_current_quotes(
    credentials: _BearerDep,
    claims: CurrentClaimsDep,
    live: LiveQuotesDep,
    previous: PreviousClosesDep,
) -> CurrentQuotes:
    def open_database() -> tuple[AssetsRepository, Quotes]:
        # Criar o client custa mais que toda a resposta em memória: só quando faz falta.
        supabase = get_rls_supabase(credentials, claims)
        return AssetsRepository(supabase=supabase), get_quotes(supabase, get_tickers_repo(supabase))

    return CurrentQuotes(live, previous, open_database)


CurrentQuotesDep = Annotated[CurrentQuotes, Depends(get_current_quotes)]


def get_portfolio_repo(supabase: SupabaseDep) -> PortfolioRepository:
    return PortfolioRepository(supabase=supabase)


PortfolioRepoDep = Annotated[PortfolioRepository, Depends(get_portfolio_repo)]


def get_portfolio_service(
    supabase: SupabaseDep,
    portfolios: PortfolioRepoDep,
    benchmarks: BenchmarksRepoDep,
    forecasts: AssetForecastsDep,
    payouts: PayoutsServiceDep,
    splits: SplitsRepoDep,
    live: LiveQuotesDep,
    previous: PreviousClosesDep,
) -> PortfolioService:
    return PortfolioService(
        portfolios=portfolios,
        assets=AssetsRepository(supabase=supabase),
        bars=DailyBarsRepository(supabase=supabase),
        benchmarks=benchmarks,
        forecasts=forecasts,
        payouts=payouts,
        splits=splits,
        live=live,
        previous=previous,
    )


PortfolioServiceDep = Annotated[PortfolioService, Depends(get_portfolio_service)]


def get_market_session_service(
    supabase: SupabaseDep,
    summaries: AssetSummariesRepoDep,
    benchmarks: BenchmarksRepoDep,
    dollar: Annotated[OfficialDollar, Depends(get_official_dollar)],
    portfolios: PortfolioServiceDep,
) -> MarketSessionService:
    return MarketSessionService(
        summaries,
        benchmarks,
        NewsRepository(supabase=supabase),
        dollar,
        portfolios,
        shows_today=get_settings().B3_PRICES_OF_THE_DAY,
    )


MarketSessionServiceDep = Annotated[MarketSessionService, Depends(get_market_session_service)]


def get_fixed_income_repo(supabase: SupabaseDep) -> FixedIncomeRepository:
    return FixedIncomeRepository(supabase=supabase)


FixedIncomeRepoDep = Annotated[FixedIncomeRepository, Depends(get_fixed_income_repo)]


def get_fixed_income_service(
    fixed_income: FixedIncomeRepoDep, portfolios: PortfolioRepoDep, benchmarks: BenchmarksRepoDep
) -> FixedIncomeService:
    return FixedIncomeService(fixed_income, portfolios, benchmarks)


FixedIncomeServiceDep = Annotated[FixedIncomeService, Depends(get_fixed_income_service)]


def get_funds_repo(supabase: SupabaseDep) -> FundsRepository:
    return FundsRepository(supabase=supabase)


FundsRepoDep = Annotated[FundsRepository, Depends(get_funds_repo)]


def get_funds_service(
    supabase: SupabaseDep, portfolios: PortfolioRepoDep, funds: FundsRepoDep
) -> FundsService:
    return FundsService(portfolios, funds, FundQuotesRepository(supabase=supabase))


FundsServiceDep = Annotated[FundsService, Depends(get_funds_service)]


def get_off_exchange_books(
    fixed_income: FixedIncomeServiceDep, funds: FundsServiceDep
) -> OffExchangeBooks:
    """Readers of fixed income and funds, by class. The only place that connects them.

    Each one receives the portfolio id and returns its ``OffExchangeBook``. A class whose
    tables do not exist yet is told as unavailable by whoever reads it.
    """
    return {
        OffExchangeClass.FIXED_INCOME: fixed_income.book,
        OffExchangeClass.FUND: funds.book,
    }


OffExchangeBooksDep = Annotated[OffExchangeBooks, Depends(get_off_exchange_books)]


def get_wealth_service(
    portfolios: PortfolioServiceDep,
    forecasts: AssetForecastsDep,
    benchmarks: BenchmarksRepoDep,
    books: OffExchangeBooksDep,
) -> WealthService:
    return WealthService(portfolios, forecasts, benchmarks, books)


WealthServiceDep = Annotated[WealthService, Depends(get_wealth_service)]


def get_portfolio_import_service(
    supabase: SupabaseDep,
    portfolios: PortfolioRepoDep,
    service: PortfolioServiceDep,
    fixed_income: FixedIncomeRepoDep,
    funds: FundsServiceDep,
) -> PortfolioImportService:
    return PortfolioImportService(
        portfolios, AssetsRepository(supabase=supabase), service, fixed_income, funds
    )


def get_orders_repo(supabase: SupabaseDep) -> OrdersRepository:
    return OrdersRepository(supabase=supabase)


def get_quotes(supabase: SupabaseDep, tickers: TickersRepoDep) -> Quotes:
    return Quotes(DailyBarsRepository(supabase=supabase), tickers)


OrdersRepoDep = Annotated[OrdersRepository, Depends(get_orders_repo)]
QuotesDep = Annotated[Quotes, Depends(get_quotes)]


def get_notifications_repo(supabase: SupabaseDep) -> NotificationsRepository:
    return NotificationsRepository(supabase=supabase)


NotificationsRepoDep = Annotated[NotificationsRepository, Depends(get_notifications_repo)]


def get_notifications_service(
    supabase: SupabaseDep,
    reads: NotificationsRepoDep,
    portfolios: PortfolioServiceDep,
    orders: OrdersRepoDep,
    forecasts: AssetForecastsDep,
    books: OffExchangeBooksDep,
) -> NotificationsService:
    return NotificationsService(
        reads, portfolios, orders, NewsRepository(supabase=supabase), forecasts, books
    )


NotificationsServiceDep = Annotated[NotificationsService, Depends(get_notifications_service)]


def get_simulated_accounts(
    supabase: SupabaseDep, orders: OrdersRepoDep, portfolios: PortfolioRepoDep, quotes: QuotesDep
) -> SimulatedAccounts:
    return SimulatedAccounts(orders, portfolios, AssetsRepository(supabase=supabase), quotes)


SimulatedAccountsDep = Annotated[SimulatedAccounts, Depends(get_simulated_accounts)]


def get_orders_service(
    supabase: SupabaseDep,
    orders: OrdersRepoDep,
    portfolios: PortfolioRepoDep,
    catalog: AssetCatalogDep,
    quotes: QuotesDep,
    accounts: SimulatedAccountsDep,
    portfolio_service: PortfolioServiceDep,
) -> OrdersService:
    return OrdersService(
        orders=orders,
        portfolios=portfolios,
        assets=AssetsRepository(supabase=supabase),
        catalog=catalog,
        quotes=quotes,
        accounts=accounts,
        portfolio_service=portfolio_service,
    )


def get_account_service(
    portfolios: PortfolioRepoDep,
    preferences: PreferencesRepoDep,
    identity: FirebaseIdentityDep,
    orders: OrdersRepoDep,
    fixed_income: FixedIncomeRepoDep,
    funds: FundsRepoDep,
    notifications: NotificationsRepoDep,
) -> AccountService:
    return AccountService(
        portfolios, preferences, identity, orders, fixed_income, funds, notifications
    )


PortfolioImportServiceDep = Annotated[PortfolioImportService, Depends(get_portfolio_import_service)]
OrdersServiceDep = Annotated[OrdersService, Depends(get_orders_service)]
AccountServiceDep = Annotated[AccountService, Depends(get_account_service)]
