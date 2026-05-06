import time
from collections import OrderedDict
from threading import Lock
from typing import Any, Hashable

CACHE_MAX_ENTRIES = 1024
CACHE_TTL_SECONDS = 60


class TTLCache:
    """In-memory LRU with per-entry TTL.

    Sits above the avasara API's existing 5-minute Redis cache. Bounded so a
    burst of distinct queries can't grow memory. Single-container only —
    swap to Redis if the MCP ever scales horizontally (v2 concern).
    """

    def __init__(self, max_entries: int = CACHE_MAX_ENTRIES, ttl_seconds: int = CACHE_TTL_SECONDS) -> None:
        self._max = max_entries
        self._ttl = ttl_seconds
        self._store: "OrderedDict[Hashable, tuple[float, Any]]" = OrderedDict()
        self._lock = Lock()

    def get(self, key: Hashable) -> Any | None:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if expires_at < time.monotonic():
                self._store.pop(key, None)
                return None
            self._store.move_to_end(key)
            return value

    def set(self, key: Hashable, value: Any) -> None:
        with self._lock:
            self._store[key] = (time.monotonic() + self._ttl, value)
            self._store.move_to_end(key)
            while len(self._store) > self._max:
                self._store.popitem(last=False)


search_cache = TTLCache()
