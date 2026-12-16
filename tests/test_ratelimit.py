"""The abuse guard: sliding windows per address, and where the address comes from."""
from __future__ import annotations

import dataclasses

import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.main import app
from app.models import MSG_BUSY
from app.ratelimit import RateLimiter, client_address
from app.settings import get_settings
from app.state import build_runtime, get_runtime


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_per_minute_limit_and_reset():
    clock = Clock()
    limiter = RateLimiter(3, 100, clock)
    assert [limiter.allow("a") for _ in range(4)] == [True, True, True, False]
    assert limiter.allow("b") is True  # other addresses are unaffected
    clock.now += 59
    assert limiter.allow("a") is False
    clock.now += 2
    assert limiter.allow("a") is True


def test_denied_requests_are_not_recorded():
    clock = Clock()
    limiter = RateLimiter(1, 100, clock)
    assert limiter.allow("a") is True
    for _ in range(5):
        assert limiter.allow("a") is False
    clock.now += 61
    assert limiter.allow("a") is True


def test_per_day_limit_and_reset():
    clock = Clock()
    limiter = RateLimiter(100, 5, clock)
    for _ in range(5):
        assert limiter.allow("a") is True
        clock.now += 61
    assert limiter.allow("a") is False
    clock.now += 86400
    assert limiter.allow("a") is True


def request(headers: dict[str, str], host: str = "10.0.0.9") -> Request:
    scope = {"type": "http", "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
             "client": (host, 5000)}
    return Request(scope)


def test_forwarded_for_is_used_only_when_trusted():
    req = request({"X-Forwarded-For": "203.0.113.7, 10.1.1.1"})
    assert client_address(req, trust_proxy=True) == "203.0.113.7"
    assert client_address(req, trust_proxy=False) == "10.0.0.9"


def test_trusted_without_header_falls_back_to_socket():
    assert client_address(request({}), trust_proxy=True) == "10.0.0.9"


@pytest.fixture
def limited_client(stub_embedder):
    settings = dataclasses.replace(get_settings(), rate_per_minute=2, rate_per_day=600, trust_proxy=True)
    runtime = build_runtime(settings, api=stub_embedder)
    app.dependency_overrides[get_runtime] = lambda: runtime
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_search_returns_429_over_the_limit_only_for_that_address(limited_client):
    def go(address):
        return limited_client.post("/api/search", json={"q": "brick mason"}, headers={"X-Forwarded-For": address})

    assert go("1.1.1.1").status_code == 200
    assert go("1.1.1.1").status_code == 200
    blocked = go("1.1.1.1")
    assert blocked.status_code == 429
    assert blocked.json() == {"error": {"code": "rate_limited", "message": MSG_BUSY}}
    assert go("2.2.2.2").status_code == 200


def test_other_routes_are_not_limited(limited_client):
    for _ in range(5):
        assert limited_client.get("/api/health").status_code == 200
