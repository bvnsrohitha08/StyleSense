"""Lightweight in-memory sliding-window rate limiter for auth recovery routes."""

from __future__ import annotations

from collections import OrderedDict, deque
from threading import Lock
import time


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window request limiter with bounded key storage."""

    def __init__(self, *, max_keys: int = 10000) -> None:
        self._buckets: OrderedDict[str, deque[float]] = OrderedDict()
        self._max_keys = max(100, int(max_keys))
        self._lock = Lock()

    def allow(self, key: str, *, max_requests: int, window_seconds: int) -> bool:
        """Record a hit for ``key`` if under limit; return False cleanly when throttled."""
        now = time.monotonic()
        cutoff = now - float(window_seconds)
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                if len(self._buckets) >= self._max_keys:
                    self._prune_or_evict(cutoff)
                bucket = deque()
                self._buckets[key] = bucket
            else:
                self._buckets.move_to_end(key)

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                return False
            bucket.append(now)
            return True

    def _prune_or_evict(self, cutoff: float) -> None:
        stale_keys = [
            k for k, dq in self._buckets.items() if not dq or dq[-1] <= cutoff
        ]
        for k in stale_keys:
            del self._buckets[k]
        while len(self._buckets) >= self._max_keys:
            self._buckets.popitem(last=False)

    def clear(self) -> None:
        """Reset all tracked rate-limit buckets (for isolated test suites)."""
        with self._lock:
            self._buckets.clear()


auth_recovery_rate_limiter = SlidingWindowRateLimiter()
