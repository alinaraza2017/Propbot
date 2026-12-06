"""Sliding-window request limits (SEC-8)."""

import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable

from app.core.errors import RateLimitedError


class RateLimiter:
    """Allows at most `limit` requests per key within `window_seconds`.

    Keys are IP addresses for sign-in and reset, user IDs for AI endpoints.
    The counters live in the API process (decision I10). Implements SEC-8.
    """

    def __init__(self, limit: int, window_seconds: float = 60.0, clock: Callable[[], float] = time.monotonic) -> None:
        """Keep the limit, the window and the monotonic clock."""
        self._limit = limit
        self._window = window_seconds
        self._clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, key: str) -> None:
        """Count one request for `key`; raise RateLimitedError when the limit is exceeded."""
        now = self._clock()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] >= self._window:
                hits.popleft()
            if len(hits) >= self._limit:
                raise RateLimitedError("Too many requests. Please try again later.")
            hits.append(now)
