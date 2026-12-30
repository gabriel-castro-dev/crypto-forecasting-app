"""Banco Central (SGS): daily CDI rate and official dollar rate (PTAX)."""

from datetime import date, datetime, timedelta

import httpx

from app.market_data.http import get_json
from app.market_data.models import BenchmarkPoint, MarketDataError

_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{series}/dados"
# A API recusa janelas de mais de 10 anos em série diária.
_WINDOW = timedelta(days=5 * 365)


class _BcbSeries:
    """One daily series."""

    source = "bcb"
    _series: int

    def __init__(self, client: httpx.Client, attempts: int = 4):
        self._client = client
        self._attempts = attempts

    def fetch_values(self, start: date) -> list[BenchmarkPoint]:
        points: list[BenchmarkPoint] = []
        today = date.today()
        while start <= today:
            end = min(start + _WINDOW, today)
            points += self._fetch_window(start, end)
            start = end + timedelta(days=1)
        return points

    def _fetch_window(self, start: date, end: date) -> list[BenchmarkPoint]:
        rows = get_json(
            self._client,
            _URL.format(series=self._series),
            {
                "formato": "json",
                "dataInicial": start.strftime("%d/%m/%Y"),
                "dataFinal": end.strftime("%d/%m/%Y"),
            },
            attempts=self._attempts,
        )
        try:
            return [
                BenchmarkPoint(
                    datetime.strptime(row["data"], "%d/%m/%Y").date(), float(row["valor"])
                )
                for row in rows
            ]
        except (KeyError, TypeError, ValueError):
            raise MarketDataError("Formato inesperado do Banco Central") from None


class BcbCdi(_BcbSeries):
    """Percent per day."""

    _series = 12


class BcbDollar(_BcbSeries):
    """Reais per dollar: the selling rate of the day, published around 13h in Brasília."""

    _series = 1
