"""Bounded cache, rate limit and list of used values, all in memory. They are emptied when the process restarts."""

import threading
import time
from collections import OrderedDict, deque
from typing import Any, Callable, Deque, Dict, Tuple

Clock = Callable[[], float]


class TtlCache:
    """Two equal requests at the same time cause one call. A failed call is not kept."""

    def __init__(self, seconds: float, size: int = 256, clock: Clock = time.monotonic) -> None:
        self._seconds, self._size, self._clock = seconds, size, clock
        self._items: "OrderedDict[Any, Tuple[float, Any]]" = OrderedDict()
        self._running: Dict[Any, threading.Lock] = {}
        self._lock = threading.Lock()

    def _find(self, key: Any) -> Any:
        found = self._items.get(key)
        if found is None:
            return None
        if self._clock() - found[0] >= self._seconds:
            del self._items[key]
            return None
        return found[1]

    def get_or_make(self, key: Any, make: Callable[[], Any]) -> Tuple[Any, bool]:
        """The value, and whether it came from the cache."""
        with self._lock:
            value = self._find(key)
            if value is not None:
                return value, True
            running = self._running.setdefault(key, threading.Lock())
        with running:
            with self._lock:
                value = self._find(key)
            if value is not None:
                return value, True
            try:
                value = make()
            finally:
                with self._lock:
                    self._running.pop(key, None)
            with self._lock:
                self._items[key] = (self._clock(), value)
                while len(self._items) > self._size:
                    self._items.popitem(last=False)
            return value, False


class UsedOnce:
    """Accepts each value once. When it is full it accepts nothing new, because forgetting a value would open the door again."""

    def __init__(self, seconds: float, size: int, clock: Clock = time.monotonic) -> None:
        self._seconds, self._size, self._clock = seconds, size, clock
        self._seen: "OrderedDict[str, float]" = OrderedDict()
        self._lock = threading.Lock()

    def first(self, value: str) -> bool:
        now = self._clock()
        with self._lock:
            while self._seen and now - next(iter(self._seen.values())) > self._seconds:
                self._seen.popitem(last=False)
            if value in self._seen or len(self._seen) >= self._size:
                return False
            self._seen[value] = now
            return True


class RateLimiter:
    def __init__(self, per_minute: int, size: int = 4096, clock: Clock = time.monotonic) -> None:
        self._limit, self._size, self._clock = per_minute, size, clock
        self._calls: "OrderedDict[Any, Deque[float]]" = OrderedDict()
        self._lock = threading.Lock()

    def allow(self, key: Any = "") -> bool:
        now = self._clock()
        with self._lock:
            calls = self._calls.setdefault(key, deque())
            self._calls.move_to_end(key)
            while calls and now - calls[0] >= 60:
                calls.popleft()
            allowed = len(calls) < self._limit
            if allowed:
                calls.append(now)
            while len(self._calls) > self._size:
                self._calls.popitem(last=False)
            return allowed
