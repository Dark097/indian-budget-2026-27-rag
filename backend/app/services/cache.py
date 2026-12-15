"""Optional exact-match cache for standalone queries only (never shared across contexts)."""

import threading
import time
from collections import OrderedDict
from functools import lru_cache


class ExactMatchCache:
    """Thread-safe LRU + TTL cache keyed by (normalized_query, doc_filter, index_version)."""

    def __init__(self, max_entries: int = 200, ttl_seconds: float = 3600.0) -> None:
        self.max_entries = max_entries
        self.ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        self._entries: OrderedDict[tuple[str, str, str], tuple[float, dict]] = OrderedDict()

    @staticmethod
    def _normalize(query: str) -> str:
        return " ".join(query.lower().strip().split())

    def get(self, query: str, doc_filter: str | None, index_version: str) -> dict | None:
        """Return cached response copy if present and unexpired."""
        key = (self._normalize(query), doc_filter or "all", index_version)
        now = time.monotonic()
        with self._lock:
            item = self._entries.get(key)
            if item is None:
                return None
            ts, payload = item
            if now - ts > self.ttl_seconds:
                self._entries.pop(key, None)
                return None
            self._entries.move_to_end(key)
            return dict(payload)

    def set(self, query: str, doc_filter: str | None, index_version: str, payload: dict) -> None:
        """Store a standalone response payload in the cache."""
        key = (self._normalize(query), doc_filter or "all", index_version)
        now = time.monotonic()
        with self._lock:
            self._entries[key] = (now, dict(payload))
            self._entries.move_to_end(key)
            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)


@lru_cache(maxsize=1)
def get_exact_cache() -> ExactMatchCache:
    """Return singleton exact-match cache."""
    return ExactMatchCache()
