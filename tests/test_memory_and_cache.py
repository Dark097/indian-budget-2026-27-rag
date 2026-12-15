"""Phase 5 unit tests for BoundedSessionMemory and ExactMatchCache."""

import time

from app.services.cache import ExactMatchCache
from app.services.memory import BoundedSessionMemory


def test_session_memory_isolation_and_bounds():
    mem = BoundedSessionMemory(max_sessions=2, max_messages_per_session=4, ttl_seconds=60.0)
    mem.append_turn("s1", "q1", "a1")
    mem.append_turn("s1", "q2", "a2")
    mem.append_turn("s1", "q3", "a3")

    # Bounded to last 4 messages (q2, a2, q3, a3)
    h1 = mem.get_history("s1")
    assert len(h1) == 4
    assert h1[0].content == "q2"
    assert mem.get_history("s2") == []

    # Max sessions eviction
    mem.append_turn("s2", "u2", "b2")
    mem.append_turn("s3", "u3", "b3")
    assert mem.get_history("s1") == []  # evicted LRU


def test_session_memory_ttl_expiry():
    mem = BoundedSessionMemory(max_sessions=10, max_messages_per_session=4, ttl_seconds=0.05)
    mem.append_turn("s1", "hello", "world")
    time.sleep(0.08)
    assert mem.get_history("s1") == []


def test_exact_match_cache_keys_filter_and_version():
    cache = ExactMatchCache(max_entries=10, ttl_seconds=60.0)
    cache.set("  Fiscal Deficit? ", "budget_at_a_glance", "v1", {"answer": "4.3%"})

    hit = cache.get("fiscal deficit?", "budget_at_a_glance", "v1")
    assert hit is not None and hit["answer"] == "4.3%"

    # Different doc_filter or index_version must miss
    assert cache.get("fiscal deficit?", "budget_speech", "v1") is None
    assert cache.get("fiscal deficit?", "budget_at_a_glance", "v2") is None
