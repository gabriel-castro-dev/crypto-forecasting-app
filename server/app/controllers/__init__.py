from app.controllers import (
    account,
    assets,
    auth,
    benchmarks,
    features,
    forecasts,
    freshness,
    insights,
    klines,
    portfolios,
    preferences,
    symbols,
    tickers,
)

routers = [
    assets.router,
    benchmarks.router,
    symbols.router,
    klines.router,
    features.router,
    tickers.router,
    forecasts.router,
    freshness.router,
    portfolios.router,
    account.router,
    preferences.router,
    insights.router,
    auth.router,
]

__all__ = ["routers"]
