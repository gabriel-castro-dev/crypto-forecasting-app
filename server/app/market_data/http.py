"""HTTP access shared by the market-data providers."""

import json
import time

import httpx

from app.market_data.models import MarketDataError

_RETRY_STATUS = {429, 500, 502, 503, 504}
_ATTEMPTS = 4
_MAX_BYTES = 50 * 1024 * 1024


def build_http_client(keep_alive: bool = True, timeout: float = 30) -> httpx.Client:
    """Client with a browser-like agent: Yahoo rejects the default library one.

    ``keep_alive=False`` opens a connection per request, for sources whose load balancer
    ties a connection to one server.
    """
    return httpx.Client(
        headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"},
        timeout=timeout,
        follow_redirects=True,
        limits=httpx.Limits(max_keepalive_connections=None if keep_alive else 0),
    )


def get_json(
    client: httpx.Client, url: str, params: dict | None = None, attempts: int = _ATTEMPTS
) -> object:
    """GET a JSON document, retrying only failures that may be temporary.

    Raises:
        MarketDataError: On a definitive refusal, after the last attempt, or when
            the body is not JSON.
    """
    try:
        return json.loads(get_bytes(client, url, params, attempts=attempts))
    except ValueError:
        raise MarketDataError(f"Resposta sem JSON em {httpx.URL(url).host}") from None


def get_bytes(
    client: httpx.Client,
    url: str,
    params: dict | None = None,
    max_bytes: int = _MAX_BYTES,
    attempts: int = _ATTEMPTS,
) -> bytes:
    """GET a file, with the same retries as ``get_json``.

    ``max_bytes`` counts decompressed bytes and is enforced while downloading, so
    a source cannot fill the memory of the job.
    """
    host = httpx.URL(url).host
    problem = ""
    for attempt in range(attempts):
        if attempt:
            time.sleep(2**attempt)
        try:
            with client.stream("GET", url, params=params) as response:
                if response.status_code in _RETRY_STATUS:
                    problem = f"HTTP {response.status_code}"
                    continue
                if not response.is_success:
                    raise MarketDataError(f"HTTP {response.status_code} em {response.url.host}")
                body = bytearray()
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) > max_bytes:
                        raise MarketDataError(f"Resposta grande demais em {host}")
                return bytes(body)
        except httpx.TransportError as error:
            problem = type(error).__name__
    raise MarketDataError(f"{problem} em {host} após {attempts} tentativa(s)")
