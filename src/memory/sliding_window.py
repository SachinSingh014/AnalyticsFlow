"""
src/memory/sliding_window.py

Reads and writes the recent message sliding window from MongoDB (Layer 1).
(Swapped from Redis to MongoDB for environments where Redis is unavailable)

Key schema:
    collection: sliding_window
    document: { session_id: "...", messages: [ {...}, {...} ] }
"""

from __future__ import annotations
import json
import datetime
from src.core.connections import get_mongo_db
from src.core.middleware import capture_event

_MAX_WINDOW  = 6       # Maximum number of messages to keep in RAM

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
        
        # Return only the last `limit` messages
        messages = doc["messages"][-limit:]
        return messages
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
        db = get_mongo_db()
        entry = {
            "role":      role,
            "content":   content,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        if agent:
            entry["agent"] = agent

        # Use $push with $slice to keep only the last _MAX_WINDOW elements
        db["sliding_window"].update_one(
            {"session_id": session_id},
            {
                "$push": {
                    "messages": {
                        "$each": [entry],
                        "$slice": -_MAX_WINDOW
                    }
                }
            },
            upsert=True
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
