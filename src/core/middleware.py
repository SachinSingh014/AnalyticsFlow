"""
src/core/middleware.py

The Event Middleware (Trace & Span Logging System).
This module implements the @capture_event decorator that wraps every agent node
and tool call, intercepting inputs, outputs, and errors to produce a 100%
deterministic, structured JSON log in logs/traces/.

The agents do NOT know they are being logged - this is purely backend plumbing.
"""

import json
import uuid
import time
import datetime
import os
from functools import wraps
from contextvars import ContextVar
from typing import Optional

# ---------------------------------------------------------
# Context Variables (Thread/Async Safe)
# These hold the current trace and span IDs for the
# duration of a single user request lifecycle.
# ---------------------------------------------------------

# The single trace ID for the current user request
_current_trace_id: ContextVar[Optional[str]] = ContextVar("trace_id", default=None)

# The current parent span ID (set when a parent node calls a child)
_current_parent_span_id: ContextVar[Optional[str]] = ContextVar("parent_span_id", default=None)

# ---------------------------------------------------------
# Trace Lifecycle Management
# ---------------------------------------------------------

def start_trace() -> str:
    """
    Called once at the start of every user request.
    Generates a new unique trace_id and injects it into context.
    Returns the trace_id so it can be stored in the graph state.
    """
    trace_id = f"req_{uuid.uuid4().hex[:12]}"
    _current_trace_id.set(trace_id)
    _current_parent_span_id.set(None)
    return trace_id

def get_trace_id() -> Optional[str]:
    """Returns the trace_id for the current request context."""
    return _current_trace_id.get()

def set_trace_id(trace_id: str):
    """Restores a trace_id into context (used when resuming async background tasks)."""
    _current_trace_id.set(trace_id)

# ---------------------------------------------------------
# Core Log Writer
# ---------------------------------------------------------

LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "logs", "traces")

def _write_log(entry: dict):
    """
    Appends a structured JSON log entry to the daily .jsonl trace file.
    """
    os.makedirs(LOG_DIR, exist_ok=True)
    date_str = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    log_file = os.path.join(LOG_DIR, f"trace_{date_str}.jsonl")
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

def _build_log_entry(
    agent: str,
    action_type: str,
    action_name: str,
    status: str,
    input_payload=None,
    output_payload=None,
    latency_ms: Optional[float] = None,
    error: Optional[str] = None,
    span_id: Optional[str] = None,
    parent_span_id: Optional[str] = None,
) -> dict:
    """
    Constructs the standardized log entry matching the schema in event_logger.md.
    """
    return {
        "trace_id": _current_trace_id.get(),
        "span_id": span_id or f"span_{uuid.uuid4().hex[:8]}",
        "parent_span_id": parent_span_id or _current_parent_span_id.get(),
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "agent": agent,
        "action_type": action_type,
        "action_name": action_name,
        "status": status,
        "attributes": {
            "input_payload": str(input_payload) if input_payload is not None else None,
            "output_payload": str(output_payload) if output_payload is not None else None,
            "latency_ms": round(latency_ms, 2) if latency_ms is not None else None,
        },
        "error": error,
    }

# ---------------------------------------------------------
# The @capture_event Decorator
# ---------------------------------------------------------

def capture_event(agent_name: str, action_type: str = "AGENT_THINKING"):
    """
    A decorator that wraps any agent node or tool function to:
    1. Log a START span with the input payload.
    2. Execute the function.
    3. Log an END span with the output payload and latency.
    4. On error, log an ERROR span with the stack trace and re-raise.

    Usage:
        @capture_event(agent_name="InteractionAgent", action_type="AGENT_THINKING")
        def interaction_node(state): ...

        @capture_event(agent_name="CodeExecutor", action_type="TOOL_CALL")
        def execute_python(code: str): ...
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            span_id = f"span_{uuid.uuid4().hex[:8]}"
            parent_span_id = _current_parent_span_id.get()
            action_name = func.__name__

            # Serialize input safely (strip LLM message noise for readability)
            input_payload = _safe_serialize(args, kwargs)

            # Write START span
            start_entry = _build_log_entry(
                agent=agent_name,
                action_type=action_type,
                action_name=action_name,
                status="START",
                input_payload=input_payload,
                span_id=span_id,
                parent_span_id=parent_span_id,
            )
            _write_log(start_entry)

            # Set this span as the parent for any nested calls
            token = _current_parent_span_id.set(span_id)
            start_time = time.monotonic()

            try:
                result = func(*args, **kwargs)
                latency_ms = (time.monotonic() - start_time) * 1000

                output_payload = _safe_serialize_result(result)

                # Write SUCCESS span
                end_entry = _build_log_entry(
                    agent=agent_name,
                    action_type=action_type,
                    action_name=action_name,
                    status="SUCCESS",
                    input_payload=input_payload,
                    output_payload=output_payload,
                    latency_ms=latency_ms,
                    span_id=span_id,
                    parent_span_id=parent_span_id,
                )
                _write_log(end_entry)
                return result

            except Exception as e:
                latency_ms = (time.monotonic() - start_time) * 1000

                # Write ERROR span
                error_entry = _build_log_entry(
                    agent=agent_name,
                    action_type=action_type,
                    action_name=action_name,
                    status="ERROR",
                    input_payload=input_payload,
                    latency_ms=latency_ms,
                    error=str(e),
                    span_id=span_id,
                    parent_span_id=parent_span_id,
                )
                _write_log(error_entry)
                raise  # Re-raise so LangGraph still sees the exception

            finally:
                # Restore the parent span context
                _current_parent_span_id.reset(token)

        return wrapper
    return decorator

# ---------------------------------------------------------
# Helper serializers
# ---------------------------------------------------------

def _safe_serialize(args, kwargs) -> str:
    """Safely serialize function arguments for logging, avoiding massive dumps."""
    try:
        # For LangGraph nodes, first arg is 'state' dict - extract user prompt only
        if args and isinstance(args[0], dict):
            state = args[0]
            return json.dumps({
                "user_original_prompt": state.get("user_original_prompt"),
                "action_type": state.get("action_type"),
            })
        return str(args[0]) if args else str(kwargs)
    except Exception:
        return "<unserializable>"

def _safe_serialize_result(result) -> str:
    """Safely serialize a function result for logging."""
    try:
        if isinstance(result, dict):
            # For LangGraph state updates, log the keys changed
            return json.dumps({
                k: str(v)[:200] for k, v in result.items()
            })
        return str(result)[:500]
    except Exception:
        return "<unserializable>"
