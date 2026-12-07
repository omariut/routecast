"""One exception handler producing the API error shape."""

import logging

from rest_framework import exceptions, status
from rest_framework.response import Response

from trips.domain.errors import NoRouteFound, ProviderError

log = logging.getLogger(__name__)


def _error(code: str, message: str, http_status: int, fields=None) -> Response:
    body = {"error": {"code": code, "message": message}}
    if fields:
        body["error"]["fields"] = fields
    return Response(body, status=http_status)


def _flatten(detail, prefix: str = "") -> dict[str, str]:
    """{'origin': {'position': ['Bad']}} -> {'origin.position': 'Bad'}."""
    if isinstance(detail, dict):
        out: dict[str, str] = {}
        for key, value in detail.items():
            name = "" if key == "non_field_errors" else key
            out.update(_flatten(value, f"{prefix}.{name}" if prefix and name else prefix or name))
        return out
    if isinstance(detail, list):
        return _flatten(detail[0], prefix) if detail else {}
    return {prefix or "request": str(detail)}


def exception_handler(exc, context):
    if isinstance(exc, exceptions.ValidationError):
        fields = _flatten(exc.detail)
        first = next(iter(fields.values()), "The request is not valid.")
        return _error("invalid_input", first, status.HTTP_400_BAD_REQUEST, fields)
    if isinstance(exc, exceptions.ParseError):
        return _error("invalid_input", "The request body is not valid JSON.", 400)
    if isinstance(exc, exceptions.Throttled):
        return _error(
            "too_many_requests",
            "Too many requests. Wait a minute and try again.",
            status.HTTP_429_TOO_MANY_REQUESTS,
        )
    if isinstance(exc, NoRouteFound):
        return _error(
            "no_route",
            "No truck route was found between these places. Try nearby places.",
            status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    if isinstance(exc, ProviderError):
        log.warning("Provider failure: %s", exc)
        return _error(
            "provider_unavailable",
            "The routing service is not responding. Try again in a minute.",
            status.HTTP_502_BAD_GATEWAY,
        )
    if isinstance(exc, exceptions.APIException):
        return _error("invalid_input", str(exc.detail), exc.status_code)
    return None
