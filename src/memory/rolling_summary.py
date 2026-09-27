"""
src/memory/rolling_summary.py

Layer 2: Rolling Summary (Chat Memory)

This module implements the second layer of the memory architecture:
a persistent, LLM-compressed summary of the conversation that lives in
MongoDB per session. It prevents the system from forgetting the original
goal, key decisions, and important findings once they slide out of the
6-message sliding window.

## MongoDB Schema
Collection: chat_memory
Document:
{
    "session_id":                 "sess_xxx",
    "user_id":                    "user_xxx",
    "summary":                    "<Narrative paragraph of what has happened>",
    "messages_summarized_count":  <int>,
    "last_summarized_message_id": "<str>",     # last message timestamp processed
    "key_entities": {
        "active_datasets":     ["file.csv", ...],
        "referenced_columns":  ["col_name", ...]
    },
    "created_at":   "<ISO datetime>",
    "last_updated": "<ISO datetime>"
}

## Trigger Strategy
This module is called from sliding_window.push_message() BEFORE the
oldest messages are evicted. When the window reaches _EVICTION_THRESHOLD
messages and a new message is pushed (7th), the oldest
_EVICT_COUNT messages are passed to this module to be compressed into
the summary. The window then trims itself normally.

## Usage
    from src.memory.rolling_summary import (
        compress_and_update_summary,
        fetch_summary,
        format_for_prompt
    )
"""

from __future__ import annotations
import json
import logging
import datetime

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from src.core.connections import get_mongo_db

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Compression LLM Prompt
# ─────────────────────────────────────────────────────────────────────────────

_COMPRESSION_SYSTEM_PROMPT = """You are a highly precise conversation memory system.

Your ONLY job is to update an existing JSON chat-memory document based on new conversation messages that are about to be evicted from the active context window.

## Current Chat Memory Document:
{current_doc}

## New Messages Being Evicted (oldest first):
{evicted_messages}

## Instructions:
1. Update "summary": Append to the existing narrative. Keep it concise (max 3 sentences total). Preserve the most important prior facts and add any new key decisions, findings, or dataset references from the evicted messages. Do NOT rewrite from scratch.
2. Update "messages_summarized_count": Add the number of new evicted messages to the current count.
3. Update "last_summarized_message_id": Set to the timestamp of the last evicted message.
4. Update "key_entities.active_datasets": MERGE (union) any new dataset filenames referenced in the evicted messages into the existing list. Remove duplicates.
5. Update "key_entities.referenced_columns": MERGE any new column names referenced. Remove duplicates. Only include real column names, not generic terms.
6. Update "last_updated" to the current ISO datetime: {now}

## Critical Rules:
- Output ONLY valid JSON. No markdown, no prose, no explanation.
- Do NOT change "session_id", "user_id", or "created_at".
- If the evicted messages contain nothing analytically important (e.g., only greetings or clarification), update only the count and timestamp. Keep the summary unchanged.
- "summary" must be a single string, not a list.
- All array fields must remain arrays (even if empty).
"""


# ─────────────────────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────────────────────

def _get_collection():
    return get_mongo_db()["chat_memory"]


def _empty_doc(session_id: str, user_id: str) -> dict:
    """Return a blank chat-memory document structure."""
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    return {
        "session_id":                 session_id,
        "user_id":                    user_id,
        "summary":                    "",
        "messages_summarized_count":  0,
        "last_summarized_message_id": None,
        "key_entities": {
            "active_datasets":    [],
            "referenced_columns": [],
        },
        "created_at":   now,
        "last_updated": now,
    }


def _format_evicted_messages(messages: list[dict]) -> str:
    """Render a list of message dicts into a readable string for the LLM."""
    if not messages:
        return "No messages."
    lines = []
    for msg in messages:
        role    = msg.get("role", "unknown").upper()
        agent   = f" ({msg['agent']})" if "agent" in msg else ""
        content = msg.get("content", "")
        ts      = msg.get("timestamp", "")
        lines.append(f"[{ts}] {role}{agent}: {content}")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def fetch_summary(session_id: str) -> dict | None:
    """
    Fetch the chat-memory document for this session.
    Returns None if no summary has been generated yet.
    """
    try:
        doc = _get_collection().find_one(
            {"session_id": session_id},
            {"_id": 0}
        )
        return doc
    except Exception as e:
        logger.warning(f"[RollingSummary] Could not fetch summary for '{session_id}': {e}")
        return None


def compress_and_update_summary(
    session_id: str,
    user_id: str,
    evicted_messages: list[dict],
    groq_api_key: str | None = None,
) -> bool:
    """
    Main entry point. Called when messages are about to be evicted from the
    sliding window. Compresses the evicted messages into the persistent
    chat-memory document stored in MongoDB.

    Parameters:
        session_id       : The session this summary belongs to.
        user_id          : The user this session belongs to.
        evicted_messages : The list of raw message dicts about to be dropped.
        groq_api_key     : Optional Groq API key override.

    Returns:
        True if successful, False if compression failed (non-fatal).
    """
    if not evicted_messages:
        return True

    import os
    api_key = groq_api_key or os.environ.get("GROQ_API_KEY_SUPERVISOR")

    # ── 1. Fetch (or create) the existing document ────────────────────────────
    col = _get_collection()
    existing = col.find_one({"session_id": session_id}, {"_id": 0})

    if not existing:
        existing = _empty_doc(session_id, user_id)

    now = datetime.datetime.now(datetime.timezone.utc).isoformat()

    # ── 2. If the current summary is empty and messages are trivial,
    #        we can skip the LLM and just record the count. ──────────────────
    evicted_text = _format_evicted_messages(evicted_messages)

    # ── 3. Call the LLM to compress ───────────────────────────────────────────
    try:
        # Strip _id if present (it's not JSON-serializable)
        doc_for_prompt = {k: v for k, v in existing.items() if k != "_id"}

        llm = ChatGroq(
            model="openai/gpt-oss-20b",   # Fast, cheap model — good for summarization
            temperature=0.0,
            api_key=api_key,
        )

        compression_messages = [
            SystemMessage(content=_COMPRESSION_SYSTEM_PROMPT.format(
                current_doc       = json.dumps(doc_for_prompt, indent=2),
                evicted_messages  = evicted_text,
                now               = now,
            )),
            HumanMessage(content="Update the chat memory document now. Output JSON only."),
        ]

        ai_response = llm.invoke(compression_messages)
        raw_output  = ai_response.content.strip()

        # Strip any markdown code fences the LLM may have added
        if raw_output.startswith("```"):
            raw_output = raw_output.split("```")[1]
            if raw_output.startswith("json"):
                raw_output = raw_output[4:]
        raw_output = raw_output.strip()

        updated_doc = json.loads(raw_output)

    except Exception as e:
        logger.error(f"[RollingSummary] LLM compression failed for '{session_id}': {e}")
        # Fallback: just increment the count without summarizing
        updated_doc = dict(existing)
        updated_doc["messages_summarized_count"] = (
            existing.get("messages_summarized_count", 0) + len(evicted_messages)
        )
        updated_doc["last_updated"] = now
        if evicted_messages:
            updated_doc["last_summarized_message_id"] = evicted_messages[-1].get("timestamp")

    # ── 4. Persist the updated document ──────────────────────────────────────
    try:
        # Always preserve the original created_at
        updated_doc["session_id"] = session_id
        updated_doc["user_id"]    = user_id
        updated_doc["created_at"] = existing.get("created_at", now)

        col.replace_one(
            {"session_id": session_id},
            updated_doc,
            upsert=True,
        )
        count = updated_doc.get("messages_summarized_count", 0)
        logger.info(f"[RollingSummary] Updated summary for '{session_id}' ({count} msgs compressed).")
        print(f"[RollingSummary] Compressed {len(evicted_messages)} messages into chat memory for session '{session_id}'.")
        return True

    except Exception as e:
        logger.error(f"[RollingSummary] Failed to persist summary for '{session_id}': {e}")
        return False


def format_for_prompt(doc: dict | None) -> str:
    """
    Format the chat-memory document into a string block for injection
    into the Supervisor's system prompt.

    Returns a compact but informative block:
        [Chat Memory — Session History]
        Summary: ...
        Datasets referenced in this chat: ...
        Columns referenced in this chat: ...
        Messages compressed so far: ...

    Returns a 'no summary' message if doc is None or empty.
    """
    if not doc:
        return "No previous chat memory for this session."

    summary = doc.get("summary", "").strip()
    if not summary:
        return "No previous chat memory for this session."

    entities   = doc.get("key_entities", {})
    datasets   = ", ".join(entities.get("active_datasets", [])) or "None"
    columns    = ", ".join(entities.get("referenced_columns", [])) or "None"
    msg_count  = doc.get("messages_summarized_count", 0)

    return (
        f"[Chat Memory — Session History]\n"
        f"Summary: {summary}\n"
        f"Datasets referenced in this chat: {datasets}\n"
        f"Columns referenced in this chat: {columns}\n"
        f"Messages compressed: {msg_count}"
    )
