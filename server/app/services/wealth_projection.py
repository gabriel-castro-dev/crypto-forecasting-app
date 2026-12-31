"""Probable range of everything a person has, from the forecasts and the rates of the papers."""

import math
from datetime import date, timedelta

from postgrest.exceptions import APIError

from app.market_data.calendar import session_after
from app.portfolio.off_exchange import OffExchangeClass, ValueBasis
from app.portfolio.projection import Range, combine, grown
from app.repositories.errors import is_missing_table
from app.schemas import wealth as out
from app.schemas.asset_forecast import AssetForecastOut
from app.services.asset_forecasts import EXPECTED_RATE, AssetForecasts
from app.services.portfolio_service import PortfolioReading
from app.services.wealth_reading import Item, money, ratio

_HORIZONS = {1: 21, 3: 63}
# Previsão mais velha que isto é de ativo que deixou de ter preço.
_FORECAST_AGE = timedelta(days=10)


class WealthProjection:
    def __init__(self, forecasts: AssetForecasts, today: date, last_session: date):
        self._forecasts = forecasts
        self._today = today
        self._last_session = last_session

    def ranges(
        self,
        reading: PortfolioReading,
        items: list[Item],
        total: float,
        cdi: float | None,
    ) -> list[out.ProjectionOut]:
        if not total:
            return []
        forecasts = self._current_forecasts([i.asset_id for i in items if i.asset_id])
        projected = (
            self._projection(months, reading, items, total, forecasts, cdi) for months in _HORIZONS
        )
        return [projection for projection in projected if projection]

    def _current_forecasts(self, asset_ids: list[int]) -> dict[int, dict[int, AssetForecastOut]]:
        """Forecasts by asset and horizon."""
        try:
            latest = self._forecasts.latest(asset_ids)
        except APIError as error:
            if not is_missing_table(error):
                raise
            return {}
        oldest = self._last_session - _FORECAST_AGE
        return {
            asset_id: {f.horizon_sessions: f for f in rows if f.reference_date >= oldest}
            for asset_id, rows in latest.items()
        }

    def _projection(
        self,
        months: int,
        reading: PortfolioReading,
        items: list[Item],
        total: float,
        forecasts: dict[int, dict[int, AssetForecastOut]],
        cdi: float | None,
    ) -> out.ProjectionOut | None:
        sessions = _HORIZONS[months]
        used = [f[sessions] for f in forecasts.values() if sessions in f]
        target = max(
            (forecast.target_date for forecast in used),
            default=session_after(self._last_session, sessions),
        )
        ranges: dict[int, Range] = {}
        fixed = covered = 0.0
        left_out = []
        for item in items:
            forecast = forecasts.get(item.asset_id, {}).get(sessions)
            if forecast:
                # Em proporção: o preço guardado muda de escala em um desdobramento.
                scale = item.value / forecast.reference_price
                ranges[item.asset_id] = Range(
                    forecast.lower * scale, forecast.median * scale, forecast.upper * scale
                )
            elif reason := _why_not(item, cdi):
                left_out.append(_not_projected(item, reason))
                continue
            else:
                fixed += self._earned(item, sessions, target, cdi)
            covered += item.value
        if not covered:
            return None
        adjusted = {i: [(day, adj) for day, _, adj in reading.bars[i]] for i in ranges}
        whole = combine(ranges, adjusted)
        step = 10 ** max(math.floor(math.log10(covered)) - 2, 0)

        def rounded(amount: float) -> float:
            return float(round(amount / step) * step)

        base = rounded(covered)
        lower, middle, upper = (
            rounded(x + fixed) for x in (whole.lower, whole.middle, whole.upper)
        )
        represents = covered >= total / 2
        # Sem o arredondamento da parte coberta: o gráfico já arredonda o que escreve.
        moves = {
            "lower": whole.lower + fixed - covered,
            "middle": whole.middle + fixed - covered,
            "upper": whole.upper + fixed - covered,
        }
        return out.ProjectionOut(
            horizon_months=months,
            horizon_sessions=sessions,
            target_date=target,
            confidence_pct=round(100 * EXPECTED_RATE),
            covered_value=base,
            covered_pct=ratio(covered, total),
            represents_portfolio=represents,
            lower=lower,
            middle=middle,
            upper=upper,
            lower_change=lower - base,
            middle_change=middle - base,
            upper_change=upper - base,
            lower_change_pct=round(100 * ((whole.lower + fixed) / covered - 1), 1),
            middle_change_pct=round(100 * ((whole.middle + fixed) / covered - 1), 1),
            upper_change_pct=round(100 * ((whole.upper + fixed) / covered - 1), 1),
            whole=out.WholeRangeOut(
                **{name: float(round(total + change)) for name, change in moves.items()},
                **{f"{name}_pct": round(100 * c / total, 1) for name, c in moves.items()},
            )
            if represents
            else None,
            uses_historical_ranges=any(forecast.is_fallback for forecast in used),
            left_out=left_out,
        )

    def _earned(self, item: Item, sessions: int, target: date, cdi: float | None) -> float:
        """Value of a paper at ``target``; after it ends, the money stays still."""
        rate, maturity = item.paper.annual_rate, item.paper.maturity
        share = 1.0
        if maturity and maturity < target:
            share = max((maturity - self._today).days, 0) / (target - self._today).days
        return grown(item.value, cdi if rate is None else float(rate), sessions * share)


def _why_not(item: Item, cdi: float | None) -> str | None:
    """Reason an item without a forecast cannot be projected by its rate either."""
    if item.asset_class is not OffExchangeClass.FIXED_INCOME:
        return "no_forecast"
    if item.paper.basis is ValueBasis.COST or (item.paper.annual_rate is None and cdi is None):
        return "no_rate"
    return None


def _not_projected(item: Item, reason: str) -> out.NotProjectedOut:
    return out.NotProjectedOut(
        key=item.key,
        name=item.name,
        asset_class=item.asset_class,
        value=money(item.value),
        reason=reason,
    )
