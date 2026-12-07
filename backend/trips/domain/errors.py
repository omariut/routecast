"""Failures that cross layers. Providers raise them; the API maps them to responses."""

from typing import Any


class ProviderError(Exception):
    """A provider failed after its retry, or answered with an error."""

    def __init__(self, message: str, status: int | None = None, body: Any = None):
        super().__init__(message)
        self.status = status
        self.body = body


class RateLimited(ProviderError):
    """HTTP 429, including an exhausted daily quota. Never retried."""


class NoRouteFound(ProviderError):
    """The router answered but found no route between the two places."""
