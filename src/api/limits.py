"""Request limits for the public demo, so one client can't monopolize a shared server."""

import time
from collections import deque
from collections.abc import Callable

# Forget clients idle for this long once this many are being tracked
MAX_CLIENTS = 10_000


class RateLimiter:
    """At most `limit` requests per client in any `window` seconds (a sliding window)."""

    def __init__(self, limit: int, window: float, clock: Callable[[], float] = time.monotonic):
        self.limit = limit
        self.window = window
        self.clock = clock
        self._requests: dict[str, deque[float]] = {}

    def allow(self, client: str) -> bool:
        """Count a request from client; False if it is over the limit (and then it isn't counted)."""
        now = self.clock()
        if len(self._requests) > MAX_CLIENTS:
            self._forget_idle(now)
        times = self._requests.setdefault(client, deque())
        while times and times[0] <= now - self.window:
            times.popleft()
        if len(times) >= self.limit:
            return False
        times.append(now)
        return True

    def _forget_idle(self, now: float) -> None:
        for client in [c for c, times in self._requests.items() if not times or times[-1] <= now - self.window]:
            del self._requests[client]
