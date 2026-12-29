from app.controllers import (
    assets,
    auth,
    benchmarks,
    features,
    forecasts,
    freshness,
    insights,
    klines,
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
    preferences.router,
    insights.router,
    auth.router,
]

__all__ = ["routers"]
