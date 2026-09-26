"""
src/memory/checkpointer.py

Redis-backed persistence for the WhiteboardState (Analytical State).

Every time the Supervisor updates the whiteboard, it is serialized and
saved here so the state survives process restarts and can be resumed
across chat sessions.

Key schema:
    checkpoint:{session_id}:whiteboard  (JSON string, TTL = 24h)
"""

from __future__ import annotations
import json
from src.core.connections import get_redis
from src.schemas.state_models import WhiteboardState
from src.core.middleware import capture_event

_TTL_SECONDS = 86400   # 24 hours


def _key(session_id: str) -> str:
    return f"checkpoint:{session_id}:whiteboard"


@capture_event(agent_name="Checkpointer", action_type="MEMORY_READ")
def load_whiteboard(session_id: str) -> WhiteboardState | None:
    """
    Load a WhiteboardState from Redis for the given session.
    Returns None if no checkpoint exists or Redis is unavailable.
    """
    try:
        r = get_redis()
        raw = r.get(_key(session_id))
        if raw is None:
            return None
        data = json.loads(raw)
        return WhiteboardState(**data)
    except Exception as e:
        print(f"[Checkpointer] Warning: could not load whiteboard for '{session_id}': {e}")
        return None


@capture_event(agent_name="Checkpointer", action_type="MEMORY_WRITE")
def save_whiteboard(session_id: str, whiteboard: WhiteboardState) -> None:
    """
    Persist the current WhiteboardState to Redis.
    Called by the Supervisor after every update_whiteboard action.
    Silently no-ops if Redis is unavailable.
    """
    try:
        r = get_redis()
        r.set(_key(session_id), whiteboard.model_dump_json(), ex=_TTL_SECONDS)
    except Exception as e:
        print(f"[Checkpointer] Warning: could not save whiteboard for '{session_id}': {e}")


def delete_whiteboard(session_id: str) -> None:
    """
    Delete the checkpoint (e.g., when a session is explicitly closed).
    """
    try:
        r = get_redis()
        r.delete(_key(session_id))
    except Exception as e:
        print(f"[Checkpointer] Warning: could not delete whiteboard for '{session_id}': {e}")
