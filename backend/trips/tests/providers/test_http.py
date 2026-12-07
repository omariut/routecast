import httpx
import pytest

from trips.domain.errors import ProviderError, RateLimited
from trips.providers import http


def use_transport(monkeypatch, responses):
    calls = []

    def handler(request):
        calls.append(request)
        status, body = responses[min(len(calls) - 1, len(responses) - 1)]
        return httpx.Response(status, json=body)

    monkeypatch.setattr(http, "_client", httpx.Client(transport=httpx.MockTransport(handler)))
    return calls


def test_rate_limit_is_not_retried(monkeypatch):
    calls = use_transport(monkeypatch, [(429, {"reason": "Daily API request limit exceeded"})])
    with pytest.raises(RateLimited):
        http.get_json("https://example.test", {}, "Test")
    assert len(calls) == 1


def test_server_error_is_retried_once_then_fails(monkeypatch):
    calls = use_transport(monkeypatch, [(500, {}), (502, {})])
    with pytest.raises(ProviderError) as info:
        http.get_json("https://example.test", {}, "Test")
    assert len(calls) == 2
    assert not isinstance(info.value, RateLimited)


def test_server_error_then_success(monkeypatch):
    calls = use_transport(monkeypatch, [(500, {}), (200, {"ok": True})])
    assert http.get_json("https://example.test", {}, "Test") == {"ok": True}
    assert len(calls) == 2


def test_client_error_is_not_retried(monkeypatch):
    calls = use_transport(monkeypatch, [(400, {"error": True})])
    with pytest.raises(ProviderError) as info:
        http.get_json("https://example.test", {}, "Test")
    assert info.value.status == 400
    assert len(calls) == 1
