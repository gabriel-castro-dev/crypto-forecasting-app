"""Turns stored forecasts into what the app shows: ranges, signals and scorecard."""

import math

from app.repositories.asset_forecasts_repository import AssetForecastsRepository
from app.schemas.asset_forecast import (
    AssetForecastOut,
    HorizonForecastOut,
    PriceRangeOut,
    RelativeStrengthOut,
    RiskLevel,
    ScorecardOut,
    SignalKind,
    SignalOut,
    VolatilityOut,
)

EXPECTED_RATE = 0.8
# Ativos do mesmo dia andam juntos: o que dá confiança é o número de pregões.
_MIN_SESSIONS_FOR_RATE = 20
_RISK_CHANGE = 0.25
_STRONG_PERCENTILE = 80
_WEAK_PERCENTILE = 20


class AssetForecasts:
    def __init__(self, repo: AssetForecastsRepository):
        self._repo = repo

    def latest(self, asset: dict) -> AssetForecastOut | None:
        """Most recent forecast, or ``None`` when the asset has none."""
        rows = self._repo.latest(asset["id"])
        if not rows:
            return None
        first = rows[0]
        return AssetForecastOut(
            market=asset["market"],
            symbol=asset["symbol"],
            origin_date=first["origin_date"],
            origin_close=first["origin_close"],
            model_version=first["model_version"],
            horizons=[_horizon(row) for row in rows],
        )

    def signals(self, asset: dict) -> list[SignalOut]:
        """Facts of the last session with a forecast; empty when nothing stands out."""
        latest = self._repo.latest(asset["id"])
        if not latest:
            return []
        today = latest[0]["origin_date"]
        ended = self._repo.ended_on(asset["id"], today)
        candidates = [
            *(_out_of_range(row) for row in ended),
            *(_strength(row) for row in latest),
            *(_risk_change(row) for row in latest),
        ]
        return [signal for signal in candidates if signal is not None]

    def scorecard(self) -> list[ScorecardOut]:
        return [_score(row) for row in self._repo.scorecard()]


def _horizon(row: dict) -> HorizonForecastOut:
    close = row["origin_close"]
    low, middle, high = (math.exp(row[f"return_q{level}"]) for level in (10, 50, 90))
    relative = None
    if row["relative_percentile"] is not None:
        relative = RelativeStrengthOut(
            percentile=row["relative_percentile"], model=row["relative_model"]
        )
    return HorizonForecastOut(
        horizon_sessions=row["horizon_sessions"],
        target_date=row["target_date"],
        range=PriceRangeOut(
            low=close * low,
            middle=close * middle,
            high=close * high,
            low_return=low - 1,
            middle_return=middle - 1,
            high_return=high - 1,
            model=row["range_model"],
            is_fallback=row["range_is_fallback"],
        ),
        volatility=VolatilityOut(
            expected=row["volatility"],
            usual=row["usual_volatility"],
            level=_risk_level(row["volatility_percentile"]),
            percentile=row["volatility_percentile"],
            model=row["volatility_model"],
            is_fallback=row["volatility_is_fallback"],
        ),
        relative_strength=relative,
    )


def _risk_level(percentile: int) -> RiskLevel:
    if percentile < 100 / 3:
        return RiskLevel.LOW
    return RiskLevel.MEDIUM if percentile < 200 / 3 else RiskLevel.HIGH


def _out_of_range(row: dict) -> SignalOut | None:
    """Compare the range that ended today with what happened."""
    outcome = row["outcome"]
    if outcome is None or outcome["in_range"]:
        return None
    below = outcome["realized_return"] < row["return_q10"]
    low, high, actual = (
        _percent(math.exp(value) - 1)
        for value in (row["return_q10"], row["return_q90"], outcome["realized_return"])
    )
    source = "faixa histórica" if row["range_is_fallback"] else "faixa provável"
    return SignalOut(
        kind=SignalKind.BELOW_RANGE if below else SignalKind.ABOVE_RANGE,
        reason=(
            f"Variou {actual} em {row['horizon_sessions']} pregões, "
            f"{'abaixo' if below else 'acima'} da {source} publicada antes: de {low} a {high}."
        ),
        date=row["target_date"],
        horizon_sessions=row["horizon_sessions"],
        is_fallback=row["range_is_fallback"],
    )


def _strength(row: dict) -> SignalOut | None:
    percentile = row["relative_percentile"]
    if percentile is None or _WEAK_PERCENTILE < percentile < _STRONG_PERCENTILE:
        return None
    strong = percentile >= _STRONG_PERCENTILE
    return SignalOut(
        kind=SignalKind.STRONGER if strong else SignalKind.WEAKER,
        reason=(
            f"O modelo coloca este ativo entre os 20% mais {'fortes' if strong else 'fracos'} "
            f"em relação ao Ibovespa nos próximos {row['horizon_sessions']} pregões."
        ),
        date=row["origin_date"],
        horizon_sessions=row["horizon_sessions"],
        is_fallback=False,
    )


def _risk_change(row: dict) -> SignalOut | None:
    change = row["volatility"] / row["usual_volatility"] - 1
    if abs(change) < _RISK_CHANGE:
        return None
    return SignalOut(
        kind=SignalKind.RISK_UP if change > 0 else SignalKind.RISK_DOWN,
        reason=(
            f"Volatilidade esperada de {_percent(row['volatility'], signed=False)} ao ano nos "
            f"próximos {row['horizon_sessions']} pregões, contra "
            f"{_percent(row['usual_volatility'], signed=False)} no último ano deste ativo."
        ),
        date=row["origin_date"],
        horizon_sessions=row["horizon_sessions"],
        is_fallback=row["volatility_is_fallback"],
    )


def _score(row: dict) -> ScorecardOut:
    enough = row["origin_dates"] >= _MIN_SESSIONS_FOR_RATE
    return ScorecardOut(
        **{name: value for name, value in row.items() if name != "range_is_fallback"},
        is_fallback=row["range_is_fallback"],
        expected_rate=EXPECTED_RATE,
        hit_rate=row["hits"] / row["evaluated"] if enough else None,
    )


def _percent(value: float, signed: bool = True) -> str:
    text = f"{value * 100:+.1f}%" if signed else f"{value * 100:.1f}%"
    return text.replace(".", ",")
