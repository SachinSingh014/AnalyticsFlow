"""
src/memory/sliding_window.py

Reads and writes the recent message sliding window from MongoDB (Layer 1).
(Swapped from Redis to MongoDB for environments where Redis is unavailable)

Key schema:
    collection: sliding_window
    document: { session_id: "...", messages: [ {...}, {...} ] }

Rolling Summary Integration (Layer 2):
    When a new message would push the window beyond _MAX_WINDOW, the oldest
    _EVICT_COUNT messages are passed to rolling_summary.compress_and_update_summary()
    BEFORE being dropped. This ensures no analytical context is ever silently
    lost — it gets compressed into the persistent chat-memory document.
"""

from __future__ import annotations
import json
import logging
import datetime
from src.core.connections import get_mongo_db
from src.core.middleware import capture_event

logger = logging.getLogger(__name__)

_MAX_WINDOW  = 6    # Maximum number of messages to keep in active window
_EVICT_COUNT = 2    # How many oldest messages to compress before eviction

@capture_event(agent_name="SlidingWindow", action_type="MEMORY_READ")
def fetch_recent_messages(session_id: str, limit: int = _MAX_WINDOW) -> list[dict]:
    """
    Return the most recent `limit` messages for the session.
    Returns an empty list if the document does not exist.
    """
    try:
        db = get_mongo_db()
        doc = db["sliding_window"].find_one({"session_id": session_id}, {"_id": 0, "messages": 1})
        if not doc or "messages" not in doc:
            return []
        messages = doc["messages"][-limit:]
        return messages
    except Exception as e:
        print(f"[SlidingWindow] Warning: could not fetch messages for '{session_id}': {e}")
        return []


@capture_event(agent_name="SlidingWindow", action_type="MEMORY_WRITE")
def push_message(
    session_id: str,
    role: str,
    content: str,
    agent: str | None = None,
    user_id: str = "user_sachin_7749",
) -> None:
    """
    Append a new message to the sliding window.

    Before evicting old messages, this function compresses them into the
    persistent Rolling Summary (Layer 2) so that analytical context is
    never silently lost.
    """
    try:
        db  = get_mongo_db()
        col = db["sliding_window"]

        new_entry = {
            "role":      role,
            "content":   content,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        if agent:
            new_entry["agent"] = agent

        # ── Check current window size BEFORE pushing ──────────────────────────
        existing = col.find_one({"session_id": session_id}, {"_id": 0, "messages": 1})
        current_messages = existing.get("messages", []) if existing else []

        # ── Trigger Layer 2 compression if the window is full ─────────────────
        if len(current_messages) >= _MAX_WINDOW:
            messages_to_evict = current_messages[:_EVICT_COUNT]
            if messages_to_evict:
                try:
                    # Import here to avoid circular import
                    from src.memory.rolling_summary import compress_and_update_summary
                    compress_and_update_summary(
                        session_id       = session_id,
                        user_id          = user_id,
                        evicted_messages = messages_to_evict,
                    )
                except Exception as compress_err:
                    # Non-fatal: log and continue — eviction still happens
                    logger.warning(f"[SlidingWindow] Rolling summary compression failed (non-fatal): {compress_err}")
                    print(f"[SlidingWindow] Warning: Could not compress evicted messages: {compress_err}")

        # ── Push the new message and keep only the last _MAX_WINDOW ───────────
        col.update_one(
            {"session_id": session_id},
            {
                "$push": {
                    "messages": {
                        "$each":  [new_entry],
                        "$slice": -_MAX_WINDOW,
                    }
                }
            },
            upsert=True,
        )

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
