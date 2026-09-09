from __future__ import annotations

"""Small in-process rate limiter for the local service boundary."""

import threading
import time
from collections import defaultdict, deque


class KnowledgeRateLimiter:
    def __init__(self, *, limit: int = 120, window_seconds: float = 60.0) -> None:
        if limit < 1 or window_seconds <= 0:
            raise ValueError("rate limiter configuration is invalid")
        self.limit = limit
        self.window_seconds = window_seconds
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            events = self._events[key]
            while events and now - events[0] >= self.window_seconds:
                events.popleft()
            if len(events) >= self.limit:
                return False
            events.append(now)
            return True
