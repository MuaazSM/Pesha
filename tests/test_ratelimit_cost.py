"""RateLimiter.allow_n: all-or-nothing charges, the per-minute override and the shared day budget."""
from __future__ import annotations

import pytest

from app.ratelimit import RateLimiter


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_allow_n_records_all_or_nothing():
    clock = Clock()
    limiter = RateLimiter(5, 100, clock)
    assert limiter.allow_n("a", 3) is True
    assert limiter.allow_n("a", 3) is False  # 6 > 5: nothing recorded
    assert limiter.allow_n("a", 2) is True  # exactly 5
    assert limiter.allow("a") is False


def test_refused_charge_records_nothing():
    clock = Clock()
    limiter = RateLimiter(3, 100, clock)
    for _ in range(5):
        assert limiter.allow_n("a", 4) is False
    assert [limiter.allow("a") for _ in range(4)] == [True, True, True, False]


def test_per_minute_override_and_shared_window():
    clock = Clock()
    limiter = RateLimiter(3, 1000, clock)
    assert limiter.allow_n("a", 200, per_minute=200) is True
    assert limiter.allow_n("a", 1, per_minute=200) is False
    assert limiter.allow("a") is False  # batch hits count against the search minute too
    clock.now += 61
    assert limiter.allow("a") is True


def test_day_limit_applies_with_override():
    clock = Clock()
    limiter = RateLimiter(30, 600, clock)
    for _ in range(3):
        assert limiter.allow_n("a", 200, per_minute=200) is True
        clock.now += 61
    assert limiter.allow_n("a", 1, per_minute=200) is False
    assert limiter.allow("a") is False
    assert limiter.allow_n("b", 601, per_minute=1000) is False
    assert limiter.allow("b") is True
    clock.now += 86400
    assert limiter.allow_n("a", 200, per_minute=200) is True


def test_allow_is_allow_n_of_one():
    clock_a, clock_b = Clock(), Clock()
    one, many = RateLimiter(2, 5, clock_a), RateLimiter(2, 5, clock_b)
    pattern = []
    for step in range(12):
        pattern.append((one.allow("x"), many.allow_n("x", 1)))
        clock_a.now += 20
        clock_b.now += 20
    assert all(a == b for a, b in pattern)
    assert [a for a, _ in pattern].count(True) == 5


def test_n_below_one_is_an_error():
    limiter = RateLimiter(3, 10, Clock())
    with pytest.raises(ValueError):
        limiter.allow_n("a", 0)
