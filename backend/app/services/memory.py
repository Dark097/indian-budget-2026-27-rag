"""Single bounded TTL session memory manager (replaces unbounded MemorySaver)."""

import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class ChatTurn:
    """Single message turn in a conversation session."""

    role: str  # "user" | "assistant"
    content: str


class BoundedSessionMemory:
    """Thread-safe LRU + TTL per-session conversation history."""

    def __init__(
        self,
        max_sessions: int = 500,
        max_messages_per_session: int = 6,
        ttl_seconds: float = 3600.0,
    ) -> None:
        self.max_sessions = max_sessions
        self.max_messages_per_session = max_messages_per_session
        self.ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        self._sessions: OrderedDict[str, tuple[float, list[ChatTurn]]] = OrderedDict()

    def _evict_expired(self, now: float) -> None:
        expired = [
            sid for sid, (ts, _) in self._sessions.items() if now - ts > self.ttl_seconds
        ]
        for sid in expired:
            self._sessions.pop(sid, None)

    def get_history(self, session_id: str) -> list[ChatTurn]:
        """Return bounded conversation history for `session_id`."""
        now = time.monotonic()
        with self._lock:
            self._evict_expired(now)
            entry = self._sessions.get(session_id)
            if entry is None:
                return []
            _, turns = entry
            self._sessions.move_to_end(session_id)
            self._sessions[session_id] = (now, turns)
            return list(turns)

    def append_turn(self, session_id: str, user_text: str, assistant_text: str) -> None:
        """Append a user + assistant exchange and trim to max_messages_per_session."""
        now = time.monotonic()
        with self._lock:
            self._evict_expired(now)
            _, turns = self._sessions.get(session_id, (now, []))
            updated = (turns + [ChatTurn("user", user_text), ChatTurn("assistant", assistant_text)])[
                -self.max_messages_per_session :
            ]
            self._sessions[session_id] = (now, updated)
            self._sessions.move_to_end(session_id)
            while len(self._sessions) > self.max_sessions:
                self._sessions.popitem(last=False)

    def clear_session(self, session_id: str) -> bool:
        """Delete a session's history; return True if it existed."""
        with self._lock:
            return self._sessions.pop(session_id, None) is not None


@lru_cache(maxsize=1)
def get_session_memory() -> BoundedSessionMemory:
    """Return singleton bounded session memory manager."""
    return BoundedSessionMemory()
