"""
src/memory/sliding_window.py

Reads and writes the recent message sliding window from Redis (Layer 1).

The window is a Redis List. New messages are RPUSH-ed; old ones are
evicted by LPOP when the list exceeds the max size.

Key schema:
    session:{session_id}:sliding_window  (Redis List, TTL = 24h)
"""

from __future__ import annotations
import json
import datetime
from src.core.connections import get_redis
from src.core.middleware import capture_event

_MAX_WINDOW  = 6       # Maximum number of messages to keep in RAM
_TTL_SECONDS = 86400   # 24 hours


def _key(session_id: str) -> str:
    return f"session:{session_id}:sliding_window"


@capture_event(agent_name="SlidingWindow", action_type="MEMORY_READ")
def fetch_recent_messages(session_id: str, limit: int = _MAX_WINDOW) -> list[dict]:
    """
    Return the most recent `limit` messages for the session.
    Returns an empty list if the key does not exist or Redis is unavailable.
    """
    try:
        r = get_redis()
        # LRANGE returns list from head (oldest) to tail (newest)
        raw_messages = r.lrange(_key(session_id), -limit, -1)
        return [json.loads(m) for m in raw_messages]
    except Exception as e:
        print(f"[SlidingWindow] Warning: could not fetch messages for '{session_id}': {e}")
        return []


@capture_event(agent_name="SlidingWindow", action_type="MEMORY_WRITE")
def push_message(session_id: str, role: str, content: str, agent: str | None = None) -> None:
    """
    Append a new message to the sliding window and evict the oldest if over limit.
    Called after each agent turn completes.
    """
    try:
        r     = get_redis()
        key   = _key(session_id)
        entry = {
            "role":      role,
            "content":   content,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        if agent:
            entry["agent"] = agent

        r.rpush(key, json.dumps(entry))

        # Evict oldest message if over the cap
        length = r.llen(key)
        if length > _MAX_WINDOW:
            r.lpop(key)

        r.expire(key, _TTL_SECONDS)

    except Exception as e:
        print(f"[SlidingWindow] Warning: could not push message for '{session_id}': {e}")


def format_for_prompt(messages: list[dict]) -> str:
    """
    Format the message list into a readable conversation block
    for injection into the Supervisor prompt.
    """
    if not messages:
        return "No recent conversation history."

    lines = []
    for msg in messages:
        role    = msg.get("role", "unknown").upper()
        agent   = f" ({msg['agent']})" if "agent" in msg else ""
        content = msg.get("content", "")
        lines.append(f"{role}{agent}: {content}")

    return "\n".join(lines)
