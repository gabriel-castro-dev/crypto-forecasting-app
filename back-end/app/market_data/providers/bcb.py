"""Banco Central (SGS): daily CDI rate."""

from datetime import date, datetime, timedelta

import httpx

from app.market_data.http import get_json
from app.market_data.models import BenchmarkPoint, MarketDataError

_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados"
# A API recusa janelas de mais de 10 anos em série diária.
_WINDOW = timedelta(days=5 * 365)


class BcbCdi:
    source = "bcb"

    def __init__(self, client: httpx.Client):
        self._client = client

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
            _URL,
            {
                "formato": "json",
                "dataInicial": start.strftime("%d/%m/%Y"),
                "dataFinal": end.strftime("%d/%m/%Y"),
            },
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
