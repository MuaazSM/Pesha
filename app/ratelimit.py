"""In-memory sliding-window rate limit per client address (PRD §7, abuse guard). No dependency."""
from __future__ import annotations

import threading
import time
from collections import deque
from typing import Callable

from starlette.requests import Request

MINUTE_S = 60.0
DAY_S = 86400.0
_SWEEP_ABOVE = 10_000  # addresses kept before idle ones are dropped


class RateLimiter:
    def __init__(self, per_minute: int, per_day: int, clock: Callable[[], float] = time.monotonic):
        self.per_minute = int(per_minute)
        self.per_day = int(per_day)
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, address: str) -> bool:
        """Record one search for `address` and return True, or return False (recording nothing) over a limit."""
        now = self._clock()
        with self._lock:
            hits = self._hits.setdefault(address, deque())
            while hits and now - hits[0] >= DAY_S:
                hits.popleft()
            if len(hits) >= self.per_day or self._in_last_minute(hits, now) >= self.per_minute:
                return False
            hits.append(now)
            if len(self._hits) > _SWEEP_ABOVE:
                self._sweep(now)
            return True

    @staticmethod
    def _in_last_minute(hits: deque[float], now: float) -> int:
        count = 0
        for stamp in reversed(hits):
            if now - stamp >= MINUTE_S:
                break
            count += 1
        return count

    def _sweep(self, now: float) -> None:
        for address in [a for a, h in self._hits.items() if not h or now - h[-1] >= DAY_S]:
            del self._hits[address]


def client_address(request: Request, trust_proxy: bool) -> str:
    """First X-Forwarded-For entry when the proxy is trusted and sent one, else the socket address."""
    if trust_proxy:
        first = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        if first:
            return first
    return request.client.host if request.client else "unknown"
