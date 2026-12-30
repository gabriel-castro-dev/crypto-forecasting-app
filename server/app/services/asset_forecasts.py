"""Turns stored forecasts into what the app shows: ranges, signals and scorecard."""

import math
from collections import defaultdict
from datetime import date

from app.market_data.models import Market
from app.repositories.asset_forecasts_repository import AssetForecastsRepository
from app.schemas.asset_forecast import (
    AssetForecastOut,
    EndedForecastOut,
    HorizonHitsOut,
    ScorecardOut,
    SignalKind,
    SignalOut,
)
from app.services.asset_indicators import volatility_level

EXPECTED_RATE = 0.8
# Ativos do mesmo dia andam juntos: o que dá confiança é o número de pregões.
_CONCLUSIVE_SESSIONS = 20
# Um aviso de risco por ativo, no horizonte de um mês; os três repetiriam o mesmo fato.
_RISK_HORIZON = 21
_RISK_CHANGE = 0.25
_STRONG_PERCENTILE = 80
_WEAK_PERCENTILE = 20
_LATEST_ENDED = 20


class AssetForecasts:
    """Reads by asset id, one or many at a time, always with the same few queries."""

    def __init__(self, repo: AssetForecastsRepository):
        self._repo = repo

    def latest(self, asset_ids: list[int]) -> dict[int, list[AssetForecastOut]]:
        """Most recent forecasts by asset, shortest horizon first.

        Assets without a current forecast are absent from the result.
        """
        result = defaultdict(list)
        for row in self._latest_rows(asset_ids):
            result[row["asset_id"]].append(_forecast(row))
        return dict(result)

    def signals(self, asset_ids: list[int]) -> dict[int, list[SignalOut]]:
        """Facts of the last session with forecasts; assets with none are absent."""
        return self._signals(asset_ids, self._latest_rows(asset_ids))

    def signals_since_previous(
        self, asset_ids: list[int]
    ) -> dict[int, list[tuple[SignalOut, bool]]]:
        """``signals``, each with whether the previous session with forecasts lacked it."""
        latest = self._latest_rows(asset_ids)
        if not latest:
            return {}
        previous = self._signals(
            asset_ids, self._repo.latest_before(asset_ids, latest[0]["origin_date"])
        )
        known = {
            (asset_id, signal.kind, signal.horizon_sessions)
            for asset_id, signals in previous.items()
            for signal in signals
        }
        return {
            asset_id: [
                (signal, (asset_id, signal.kind, signal.horizon_sessions) not in known)
                for signal in signals
            ]
            for asset_id, signals in self._signals(asset_ids, latest).items()
        }

    def changes_since(
        self, asset_ids: list[int], start: date, until: date
    ) -> dict[int, list[SignalOut]]:
        """At most one missed range and one change of risk by asset, the latest of each.

        A change of risk counts from the session where it began, and only while it lasts.
        """
        if not asset_ids:
            return {}
        result = defaultdict(list)
        missed = {r["asset_id"]: r for r in self._repo.missed_ranges(asset_ids, start, until)}
        for asset_id, row in missed.items():
            result[asset_id].append(_out_of_range(row))
        began: dict[int, SignalOut | None] = {}
        for row in self._repo.since(asset_ids, start, _RISK_HORIZON):
            asset_id, signal = row["asset_id"], _risk_change(row)
            if asset_id not in began:
                # O primeiro pregão da janela é só o ponto de partida.
                began[asset_id] = signal and signal.model_copy(update={"date": start})
            elif (signal and signal.kind) != (began[asset_id] and began[asset_id].kind):
                began[asset_id] = signal
        for asset_id, signal in began.items():
            if signal and signal.date > start:
                result[asset_id].append(signal)
        return dict(result)

    def _signals(self, asset_ids: list[int], latest: list[dict]) -> dict[int, list[SignalOut]]:
        if not latest:
            return {}
        ended = self._repo.ended_on(asset_ids, latest[0]["origin_date"])
        result = defaultdict(list)
        for find, rows in ((_out_of_range, ended), (_strength, latest), (_risk_change, latest)):
            for row in rows:
                signal = find(row)
                if signal is not None:
                    result[row["asset_id"]].append(signal)
        return dict(result)

    def scorecard(self, market: Market) -> ScorecardOut:
        horizons = [_hits(row) for row in self._repo.scorecard(market)]
        sessions = max((row.sessions for row in horizons), default=0)
        return ScorecardOut(
            market=market,
            expected_rate=EXPECTED_RATE,
            hits=sum(row.hits for row in horizons),
            total=sum(row.total for row in horizons),
            historical=sum(row.historical for row in horizons),
            sessions=sessions,
            is_conclusive=sessions >= _CONCLUSIVE_SESSIONS,
            from_=min((row.from_ for row in horizons), default=None),
            to=max((row.to for row in horizons), default=None),
            horizons=horizons,
            latest=[_ended(row) for row in self._repo.last_ended(market, _LATEST_ENDED)],
        )

    def _latest_rows(self, asset_ids: list[int]) -> list[dict]:
        return self._repo.latest(asset_ids) if asset_ids else []


def _price(row: dict, log_return: float) -> float:
    return row["origin_close"] * math.exp(log_return)


def _forecast(row: dict) -> AssetForecastOut:
    return AssetForecastOut(
        horizon_sessions=row["horizon_sessions"],
        reference_price=row["origin_close"],
        reference_date=row["origin_date"],
        target_date=row["target_date"],
        lower=_price(row, row["return_q10"]),
        median=_price(row, row["return_q50"]),
        upper=_price(row, row["return_q90"]),
        is_fallback=row["range_is_fallback"],
        volatility=row["volatility"] * 100,
        usual_volatility=row["usual_volatility"] * 100,
        volatility_level=volatility_level(row["volatility"] * 100),
        volatility_is_fallback=row["volatility_is_fallback"],
        relative_percentile=row["relative_percentile"],
        model_version=row["model_version"],
    )


def _out_of_range(row: dict) -> SignalOut | None:
    """Compare the range that ended today with what happened."""
    outcome = row["outcome"]
    if outcome is None or outcome["in_range"]:
        return None
    below = outcome["realized_return"] < row["return_q10"]
    return SignalOut(
        kind=SignalKind.BELOW_RANGE if below else SignalKind.ABOVE_RANGE,
        reason_values={
            "lower": _price(row, row["return_q10"]),
            "upper": _price(row, row["return_q90"]),
            "reference_price": row["origin_close"],
            "price": _price(row, outcome["realized_return"]),
        },
        date=row["target_date"],
        horizon_sessions=row["horizon_sessions"],
        is_fallback=row["range_is_fallback"],
    )


def _strength(row: dict) -> SignalOut | None:
    percentile = row["relative_percentile"]
    if percentile is None or _WEAK_PERCENTILE < percentile < _STRONG_PERCENTILE:
        return None
    return SignalOut(
        kind=SignalKind.STRONGER if percentile >= _STRONG_PERCENTILE else SignalKind.WEAKER,
        reason_values={"relative_percentile": percentile},
        date=row["origin_date"],
        horizon_sessions=row["horizon_sessions"],
        is_fallback=False,
    )


def _risk_change(row: dict) -> SignalOut | None:
    change = row["volatility"] / row["usual_volatility"] - 1
    if row["horizon_sessions"] != _RISK_HORIZON or abs(change) < _RISK_CHANGE:
        return None
    return SignalOut(
        kind=SignalKind.RISK_UP if change > 0 else SignalKind.RISK_DOWN,
        reason_values={
            "volatility": row["volatility"] * 100,
            "usual_volatility": row["usual_volatility"] * 100,
        },
        date=row["origin_date"],
        horizon_sessions=row["horizon_sessions"],
        is_fallback=row["volatility_is_fallback"],
    )


def _hits(row: dict) -> HorizonHitsOut:
    return HorizonHitsOut(
        horizon_sessions=row["horizon_sessions"],
        hits=row["hits"],
        total=row["total"],
        historical=row["historical"],
        sessions=row["sessions"],
        is_conclusive=row["sessions"] >= _CONCLUSIVE_SESSIONS,
        from_=row["first_origin"],
        to=row["last_target"],
    )


def _ended(row: dict) -> EndedForecastOut:
    return EndedForecastOut(
        symbol=row["asset"]["symbol"],
        horizon_sessions=row["horizon_sessions"],
        reference_date=row["origin_date"],
        target_date=row["target_date"],
        lower=_price(row, row["return_q10"]),
        upper=_price(row, row["return_q90"]),
        final_price=_price(row, row["outcome"]["realized_return"]),
        hit=row["outcome"]["in_range"],
        is_fallback=row["range_is_fallback"],
    )
