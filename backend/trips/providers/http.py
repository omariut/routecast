"""Shared HTTP client: explicit timeouts, one retry, failures mapped to ProviderError."""

from typing import Any

import httpx

from trips.domain.errors import ProviderError, RateLimited

__all__ = ["ProviderError", "RateLimited", "client", "get_json"]

TIMEOUT = httpx.Timeout(20.0, connect=5.0)


_client: httpx.Client | None = None


def client() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(timeout=TIMEOUT, headers={"User-Agent": "RouteCast/0.1"})
    return _client


def _body(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return response.text[:500]


def get_json(url: str, params: dict[str, Any], name: str) -> Any:
    """GET with one retry on network errors and 5xx. 429 raises RateLimited at once."""
    last_error: ProviderError | None = None
    for _attempt in range(2):
        try:
            response = client().get(url, params=params)
        except httpx.HTTPError as exc:
            last_error = ProviderError(f"{name} could not be reached: {type(exc).__name__}")
            continue
        if response.status_code == 429:
            raise RateLimited(f"{name} rate limit reached", 429, _body(response))
        if response.status_code >= 500:
            last_error = ProviderError(
                f"{name} failed with HTTP {response.status_code}",
                response.status_code,
                _body(response),
            )
            continue
        if response.status_code >= 400:
            raise ProviderError(
                f"{name} rejected the request with HTTP {response.status_code}",
                response.status_code,
                _body(response),
            )
        return response.json()
    assert last_error is not None
    raise last_error
