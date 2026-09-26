"""
src/memory/global_store.py

Manages the user-level Global Memory (Layer 3) stored in MongoDB.

READ  — any agent may call fetch_global_memory().
WRITE — ONLY the Memory Manager Agent may call save_global_memory()
        or delete_global_memory(). All other agents are forbidden from
        writing to this collection directly.

Schema (one document per memory entry):
    {
        "user_id":      str,   # unique user identifier
        "category":     str,   # "demographic" | "formatting_preference" |
                               # "analytical_constraint" | "domain_knowledge"
        "memory_key":   str,   # unique key within category (enables upsert)
        "memory_value": str,   # the actual rule / fact
        "last_updated": str    # ISO-8601 timestamp (UTC)
    }

The memory_key uniqueness constraint prevents database bloat:
  - Old rule under the same key is OVERWRITTEN, never stacked.
"""

from __future__ import annotations
from datetime import datetime, timezone
from pymongo import UpdateOne
from src.core.connections import get_mongo_db
from src.core.middleware import capture_event


@capture_event(agent_name="GlobalStore", action_type="MEMORY_READ")
def fetch_global_memory(user_id: str) -> dict:
    """
    Fetch all global memory entries for a user from MongoDB
    and return them as a structured dict grouped by category.

    Returns:
        {
            "demographic":          {"user_name": "Sachin Singh"},
            "domain_knowledge":     {"technical_stack": "..."},
            "formatting_preference":{"chart_style": "..."},
        }
    If MongoDB is unreachable, returns an empty dict gracefully.
    """
    try:
        db = get_mongo_db()
        col = db["global_memory"]
        docs = list(col.find({"user_id": user_id}, {"_id": 0}))

        grouped: dict[str, dict] = {}
        for doc in docs:
            category  = doc.get("category", "other")
            mem_key   = doc.get("memory_key", "")
            mem_value = doc.get("memory_value", "")
            if category not in grouped:
                grouped[category] = {}
            grouped[category][mem_key] = mem_value

        return grouped

    except Exception as e:
        # Never crash the agent because memory is unavailable
        print(f"[GlobalStore] Warning: could not fetch global memory: {e}")
        return {}


def format_for_prompt(memory: dict) -> str:
    """
    Flatten the grouped memory dict into a readable string
    suitable for injection into a system prompt.

    Example output:
        [Demographic]
          user_name: Sachin Singh

        [Formatting Preference]
          chart_style: Prefers high-contrast bar charts. Dislikes pie charts.

        [Domain Knowledge]
          technical_stack: Specializes in AI/ML, PyTorch, TensorFlow...
    """
    if not memory:
        return "No user context available."

    lines = []
    for category, entries in memory.items():
        # Prettify category key: "formatting_preference" -> "Formatting Preference"
        label = category.replace("_", " ").title()
        lines.append(f"[{label}]")
        for k, v in entries.items():
            lines.append(f"  {k}: {v}")
        lines.append("")          # blank line between categories

    return "\n".join(lines).strip()


# ─────────────────────────────────────────────────────────────────────────────
# WRITE FUNCTIONS — called ONLY by the Memory Manager Agent
# ─────────────────────────────────────────────────────────────────────────────

VALID_CATEGORIES = {
    "demographic",
    "formatting_preference",
    "analytical_constraint",
    "domain_knowledge",
}


@capture_event(agent_name="GlobalStore", action_type="MEMORY_WRITE")
def save_global_memory(
    user_id: str,
    category: str,
    memory_key: str,
    memory_value: str,
) -> dict:
    """
    Upsert a single Global Memory entry for a user.

    Uses MongoDB UpdateOne with upsert=True, keyed on
    (user_id, category, memory_key). This guarantees:
      - If the key already exists  → value is OVERWRITTEN (no bloat).
      - If the key does not exist  → a new document is created.

    Args:
        user_id:      The user identifier.
        category:     Must be one of VALID_CATEGORIES.
        memory_key:   Unique key within this category (e.g. "chart_style").
        memory_value: The rule/fact to persist.

    Returns:
        {"status": "upserted"|"updated"|"error", "memory_key": ..., "error": ...}
    """
    if category not in VALID_CATEGORIES:
        msg = (
            f"[GlobalStore] Invalid category '{category}'. "
            f"Must be one of {sorted(VALID_CATEGORIES)}."
        )
        print(msg)
        return {"status": "error", "memory_key": memory_key, "error": msg}

    try:
        db  = get_mongo_db()
        col = db["global_memory"]

        now = datetime.now(timezone.utc).isoformat()

        result = col.update_one(
            filter={
                "user_id":    user_id,
                "category":   category,
                "memory_key": memory_key,
            },
            update={
                "$set": {
                    "memory_value": memory_value,
                    "last_updated": now,
                },
                # Only set these fields on INSERT (first time this key is seen)
                "$setOnInsert": {
                    "user_id":    user_id,
                    "category":   category,
                    "memory_key": memory_key,
                },
            },
            upsert=True,
        )

        action = "upserted" if result.upserted_id else "updated"
        print(
            f"[GlobalStore] Memory {action}: "
            f"user={user_id} | category={category} | key={memory_key}"
        )
        return {"status": action, "memory_key": memory_key, "error": None}

    except Exception as e:
        error_msg = f"[GlobalStore] Failed to save memory: {e}"
        print(error_msg)
        return {"status": "error", "memory_key": memory_key, "error": error_msg}


@capture_event(agent_name="GlobalStore", action_type="MEMORY_DELETE")
def delete_global_memory(user_id: str, category: str, memory_key: str) -> dict:
    """
    Remove a specific Global Memory entry (used when a rule is superseded
    and cannot simply be overwritten with a new value).

    Args:
        user_id:    The user identifier.
        category:   Category the entry belongs to.
        memory_key: The exact key to delete.

    Returns:
        {"status": "deleted"|"not_found"|"error", "memory_key": ..., "error": ...}
    """
    try:
        db  = get_mongo_db()
        col = db["global_memory"]

        result = col.delete_one({
            "user_id":    user_id,
            "category":   category,
            "memory_key": memory_key,
        })

        if result.deleted_count > 0:
            print(
                f"[GlobalStore] Memory deleted: "
                f"user={user_id} | category={category} | key={memory_key}"
            )
            return {"status": "deleted", "memory_key": memory_key, "error": None}
        else:
            print(f"[GlobalStore] Memory key '{memory_key}' not found — nothing deleted.")
            return {"status": "not_found", "memory_key": memory_key, "error": None}

    except Exception as e:
        error_msg = f"[GlobalStore] Failed to delete memory: {e}"
        print(error_msg)
        return {"status": "error", "memory_key": memory_key, "error": error_msg}
