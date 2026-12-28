from app.controllers import (
    auth,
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
