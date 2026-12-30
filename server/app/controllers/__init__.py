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
    news,
    orders,
    portfolios,
    preferences,
    symbols,
    tickers,
)

routers = [
    assets.router,
    benchmarks.router,
    news.router,
    symbols.router,
    klines.router,
    features.router,
    tickers.router,
    forecasts.router,
    freshness.router,
    portfolios.router,
    orders.router,
    orders.simulations_router,
    account.router,
    preferences.router,
    insights.router,
    auth.router,
]

__all__ = ["routers"]
