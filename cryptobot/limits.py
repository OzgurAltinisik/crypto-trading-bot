"""How often one visitor or chat may ask for something."""
from __future__ import annotations

import threading
import time
from collections import deque


class RateLimiter:
    """At most `max_hits` per key in a sliding window, in memory."""

    def __init__(self, max_hits: int, window_seconds: float, max_keys: int = 10_000):
        self.max_hits, self.window, self.max_keys = max_hits, window_seconds, max_keys
        self.hits: dict[str, deque] = {}
        self.lock = threading.Lock()

    def hit(self, key: str) -> bool:
        now = time.monotonic()
        with self.lock:
            if len(self.hits) >= self.max_keys:                    # forget everyone who has gone quiet
                self.hits = {k: q for k, q in self.hits.items() if q and now - q[-1] <= self.window}
            q = self.hits.setdefault(key, deque())
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.max_hits:
                return False
            q.append(now)
            return True
