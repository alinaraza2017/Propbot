"""Keeps LLM calls under a provider's tokens-per-minute limit (development switch, decision I79)."""

import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Final

_WINDOW_SECONDS: Final = 60.0


class TokenPacer:
    """Waits before a call until the tokens of the last minute leave room for it.

    A limit of 0 switches pacing off. Implements OPS-5, REL-5.
    """

    def __init__(
        self,
        tokens_per_minute: int,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """Keep the limit and the time functions (tests pass fakes)."""
        self._tokens_per_minute = tokens_per_minute
        self._clock = clock
        self._sleep = sleep
        self._used: deque[tuple[float, int]] = deque()
        self._lock = threading.Lock()

    def wait_for(self, estimated_tokens: int) -> None:
        """Block until `estimated_tokens` fit into the current minute (a single larger call runs alone)."""
        if not self._tokens_per_minute:
            return
        with self._lock:
            self._forget_old()
            while self._used and sum(tokens for _, tokens in self._used) + estimated_tokens > self._tokens_per_minute:
                self._sleep(max(self._used[0][0] + _WINDOW_SECONDS - self._clock(), 0.1))
                self._forget_old()

    def record(self, tokens: int) -> None:
        """Count the tokens a finished call used."""
        with self._lock:
            self._used.append((self._clock(), tokens))

    def _forget_old(self) -> None:
        while self._used and self._clock() - self._used[0][0] >= _WINDOW_SECONDS:
            self._used.popleft()
