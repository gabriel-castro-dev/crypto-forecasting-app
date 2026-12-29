"""HTTP access shared by the market-data providers."""

import time

import httpx

from app.market_data.models import MarketDataError

_RETRY_STATUS = {429, 500, 502, 503, 504}
_ATTEMPTS = 4


def build_http_client() -> httpx.Client:
    """Client with a browser-like agent: Yahoo rejects the default library one."""
    return httpx.Client(
        headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"},
        timeout=30,
        follow_redirects=True,
    )


def get_json(client: httpx.Client, url: str, params: dict | None = None) -> object:
    """GET a JSON document, retrying only failures that may be temporary.

    Raises:
        MarketDataError: On a definitive refusal, after the last attempt, or when
            the body is not JSON.
    """
    problem = ""
    for attempt in range(_ATTEMPTS):
        if attempt:
            time.sleep(2**attempt)
        try:
            response = client.get(url, params=params)
        except httpx.TransportError as error:
            problem = type(error).__name__
            continue
        if response.status_code in _RETRY_STATUS:
            problem = f"HTTP {response.status_code}"
            continue
        if not response.is_success:
            raise MarketDataError(f"HTTP {response.status_code} em {response.url.host}")
        try:
            return response.json()
        except ValueError:
            raise MarketDataError(f"Resposta sem JSON em {response.url.host}") from None
    raise MarketDataError(f"{problem} em {httpx.URL(url).host} após {_ATTEMPTS} tentativas")
