import time
from collections import defaultdict
from threading import Lock

RATE_LIMIT_WINDOW_SECONDS = 5 * 60
RATE_LIMIT_REQUESTS = 30
RATE_LIMIT_BURST = 10


class RateLimited(Exception):
    pass


class TokenBucket:
    """Per-key token bucket.

    Used per hashed-IP at the MCP layer. The avasara API's existing
    public_rate_limit does not see Poke users individually because the MCP
    container is a single client from the API's perspective, so this is the
    only meaningful per-user limit for the no-auth wedge.
    """

    def __init__(
        self,
        capacity: int = RATE_LIMIT_BURST,
        refill_rate_per_sec: float = RATE_LIMIT_REQUESTS / RATE_LIMIT_WINDOW_SECONDS,
    ) -> None:
        self._capacity = capacity
        self._refill = refill_rate_per_sec
        self._buckets: dict[str, tuple[float, float]] = defaultdict(lambda: (capacity, time.monotonic()))
        self._lock = Lock()

    def consume(self, key: str, cost: float = 1.0) -> None:
        with self._lock:
            tokens, last = self._buckets[key]
            now = time.monotonic()
            tokens = min(self._capacity, tokens + (now - last) * self._refill)
            if tokens < cost:
                self._buckets[key] = (tokens, now)
                raise RateLimited("rate limited, try again in a minute")
            self._buckets[key] = (tokens - cost, now)


bucket = TokenBucket()
