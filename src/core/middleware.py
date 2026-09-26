"""
src/core/middleware.py

The Event Middleware (Trace & Span Logging System).
Implements the @capture_event decorator that wraps every agent node
and tool call to produce deterministic, structured JSON logs in logs/traces/.

Fixes applied:
  1. Recursive parent spans eliminated — parent_span_id is captured BEFORE
     the span_id is pushed into context, so START and SUCCESS always share the
     same static parent.
  2. Waterfall linkage repaired — main.py writes a global root_span_id at
     trace start so every sequential LangGraph node inherits a common parent.
  3. Payload stringification removed — Pydantic models are serialised via
     .model_dump(), plain dicts are passed through as-is, and json.dumps()
     handles final serialisation in the file writer.
"""

import json
import uuid
import time
import datetime
import os
from functools import wraps
from contextvars import ContextVar
from typing import Optional, Any

# ---------------------------------------------------------
# Context Variables  (thread / async safe)
# ---------------------------------------------------------

_current_trace_id: ContextVar[Optional[str]] = ContextVar("trace_id", default=None)
_current_parent_span_id: ContextVar[Optional[str]] = ContextVar("parent_span_id", default=None)
_current_session_id: ContextVar[Optional[str]] = ContextVar("session_id", default=None)

# ---------------------------------------------------------
# Trace lifecycle
# ---------------------------------------------------------

def start_trace() -> str:
    """
    Call once per user request.
    Generates a unique trace_id, resets parent context, returns the trace_id.
    """
    trace_id = f"req_{uuid.uuid4().hex[:12]}"
    _current_trace_id.set(trace_id)
    _current_parent_span_id.set(None)
    return trace_id


def set_root_span(span_id: str):
    """
    Sets a global 'root' span for the current trace so that all sequential
    LangGraph nodes inherit a common parent (fixes broken waterfall linkage).
    """
    _current_parent_span_id.set(span_id)


def get_trace_id() -> Optional[str]:
    return _current_trace_id.get()


def set_trace_id(trace_id: str):
    """Restore a trace_id into context (used by async background tasks)."""
    _current_trace_id.set(trace_id)

def set_session_id(session_id: str):
    """Sets the current session_id so it can be attached to trace logs."""
    _current_session_id.set(session_id)

# ---------------------------------------------------------
# Log directory
# ---------------------------------------------------------

_LOG_DIR = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "logs", "traces")
)

# ---------------------------------------------------------
# Payload serialisation helpers  (Fix 3)
# ---------------------------------------------------------

def _to_dict(value: Any) -> Any:
    """
    Recursively convert a value to a JSON-serialisable structure.
    - Pydantic v2 BaseModel  → .model_dump()
    - Pydantic v1 BaseModel  → .dict()
    - dict                   → recurse values
    - everything else        → repr string (capped at 500 chars)
    """
    if value is None:
        return None

    # Pydantic v2
    if hasattr(value, "model_dump"):
        return value.model_dump()

    # Pydantic v1
    if hasattr(value, "dict") and callable(value.dict):
        return value.dict()

    if isinstance(value, dict):
        return {k: _to_dict(v) for k, v in value.items()}

    if isinstance(value, (list, tuple)):
        return [_to_dict(v) for v in value]

    # Primitive types pass through unchanged
    if isinstance(value, (str, int, float, bool)):
        return value

    # Fallback
    return repr(value)[:500]


def _serialize_state_input(args, kwargs) -> Any:
    """
    For LangGraph nodes the first positional arg is the AgentState dict.
    We log only the fields relevant for debugging to keep logs lean.
    """
    if args and isinstance(args[0], dict):
        state: dict = args[0]
        return {
            "user_original_prompt": state.get("user_original_prompt"),
            "action_type": state.get("action_type"),
        }
    if kwargs:
        return _to_dict(kwargs)
    return _to_dict(args[0]) if args else None


def _serialize_result(result: Any) -> Any:
    """
    For LangGraph state-update dicts we recurse through values.
    Pydantic payloads inside are expanded via _to_dict.
    """
    if isinstance(result, dict):
        return {k: _to_dict(v) for k, v in result.items()}
    return _to_dict(result)

# ---------------------------------------------------------
# Core log writer
# ---------------------------------------------------------

def _write_log(entry: dict):
    """Append one JSON object (one line) to the daily .jsonl trace file."""
    os.makedirs(_LOG_DIR, exist_ok=True)
    date_str = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    log_file = os.path.join(_LOG_DIR, f"trace_{date_str}.jsonl")
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, default=str) + "\n")


def _build_log_entry(
    *,
    agent: str,
    action_type: str,
    action_name: str,
    status: str,
    span_id: str,
    parent_span_id: Optional[str],   # always passed explicitly — never inferred
    input_payload: Any = None,
    output_payload: Any = None,
    latency_ms: Optional[float] = None,
    error: Optional[str] = None,
) -> dict:
    return {
        "trace_id": _current_trace_id.get(),
        "session_id": _current_session_id.get(),
        "span_id": span_id,
        "parent_span_id": parent_span_id,   # Fix 1 & 2: static, never self-referential
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "agent": agent,
        "action_type": action_type,
        "action_name": action_name,
        "status": status,
        "attributes": {
            "input_payload": input_payload,   # Fix 3: nested dict, not a string
            "output_payload": output_payload,
            "latency_ms": round(latency_ms, 2) if latency_ms is not None else None,
        },
        "error": error,
    }

# ---------------------------------------------------------
# @capture_event decorator
# ---------------------------------------------------------

def capture_event(agent_name: str, action_type: str = "AGENT_THINKING"):
    """
    Wraps an agent node or tool function to emit START → SUCCESS / ERROR spans.

    Span contract:
      • span_id      — unique per invocation, generated here.
      • parent_span_id — the value of _current_parent_span_id at the moment
                         the decorator fires (before we push our own span_id).
                         Both START and SUCCESS/ERROR logs receive the same
                         static value — they are never their own parent.

    Usage:
        @capture_event(agent_name="InteractionAgent", action_type="AGENT_THINKING")
        def interaction_node(state): ...
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # --- Generate IDs ---
            span_id = f"span_{uuid.uuid4().hex[:8]}"

            # Fix 1: capture the parent BEFORE we push our own span into context.
            parent_span_id = _current_parent_span_id.get()

            action_name = func.__name__
            input_payload = _serialize_state_input(args, kwargs)

            # --- START span ---
            _write_log(_build_log_entry(
                agent=agent_name,
                action_type=action_type,
                action_name=action_name,
                status="START",
                span_id=span_id,
                parent_span_id=parent_span_id,   # static — never self
                input_payload=input_payload,
            ))

            # Push our span_id so nested child calls list us as their parent
            token = _current_parent_span_id.set(span_id)
            start_time = time.monotonic()

            try:
                result = func(*args, **kwargs)
                latency_ms = (time.monotonic() - start_time) * 1000

                # --- SUCCESS span ---
                _write_log(_build_log_entry(
                    agent=agent_name,
                    action_type=action_type,
                    action_name=action_name,
                    status="SUCCESS",
                    span_id=span_id,
                    parent_span_id=parent_span_id,   # same static value as START
                    input_payload=input_payload,
                    output_payload=_serialize_result(result),
                    latency_ms=latency_ms,
                ))
                return result

            except Exception as e:
                latency_ms = (time.monotonic() - start_time) * 1000

                # --- ERROR span ---
                _write_log(_build_log_entry(
                    agent=agent_name,
                    action_type=action_type,
                    action_name=action_name,
                    status="ERROR",
                    span_id=span_id,
                    parent_span_id=parent_span_id,
                    input_payload=input_payload,
                    latency_ms=latency_ms,
                    error=str(e),
                ))
                raise  # re-raise so LangGraph still sees the exception

            finally:
                # Restore parent context for the caller
                _current_parent_span_id.reset(token)

        return wrapper
    return decorator
