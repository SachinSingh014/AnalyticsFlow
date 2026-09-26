"""
src/memory/global_store.py

Global Memory (Layer 3) — MongoDB I/O for the Memory Manager.

READ path  : fetch_global_memory()  — called by Context Hydrator / Supervisor.
WRITE path : save_global_memory()   — called EXCLUSIVELY by the Memory Manager Agent.

Schema enforced on every write:
  {
    "user_id"      : str,             # user identifier
    "category"     : str,             # one of VALID_CATEGORIES
    "memory_key"   : str,             # short unique key (e.g. "chart_style")
    "memory_value" : str,             # the stored rule / fact
    "last_updated" : str (ISO-8601)   # auto-set on every upsert
  }

The memory_key acts as a natural primary-key so that updating an existing
preference OVERWRITES the old value instead of creating a duplicate row.
This prevents Global Memory from becoming a bloated conflict log.
"""

from __future__ import annotations
from datetime import datetime, timezone
from pymongo import UpdateOne
from src.core.connections import get_mongo_db
from src.core.middleware import capture_event

# ------------------------------------------------------------------
# Valid categories — enforced by the Memory Manager before writing
# ------------------------------------------------------------------
VALID_CATEGORIES = frozenset({
    "demographic",
    "formatting_preference",
    "analytical_constraint",
    "domain_knowledge",
})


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


@capture_event(agent_name="GlobalStore", action_type="MEMORY_WRITE")
def save_global_memory(
    user_id: str,
    category: str,
    memory_key: str,
    memory_value: str,
) -> dict:
    """
    Upsert a single global memory record into MongoDB.

    Called EXCLUSIVELY by the Memory Manager Agent.
    No other agent may write to this collection directly.

    Uses UpdateOne with upsert=True keyed on (user_id, category, memory_key).
    This means:
      - If the key already exists  -> the value is OVERWRITTEN (no duplicate)
      - If the key does not exist  -> a new document is CREATED

    Args:
        user_id      : Identifier for the user.
        category     : Must be one of VALID_CATEGORIES.
        memory_key   : Short, descriptive unique key (e.g. 'chart_style').
        memory_value : The stored rule or fact (plain string or JSON string).

    Returns:
        {"status": "saved"|"rejected", "reason": str}
    """
    # ── Category guard ────────────────────────────────────────────────────────
    if category not in VALID_CATEGORIES:
        reason = (
            f"Invalid category '{category}'. "
            f"Must be one of: {sorted(VALID_CATEGORIES)}"
        )
        print(f"[GlobalStore] WRITE REJECTED — {reason}")
        return {"status": "rejected", "reason": reason}

    # ── Key guard ─────────────────────────────────────────────────────────────
    if not memory_key or not memory_key.strip():
        reason = "memory_key cannot be empty."
        print(f"[GlobalStore] WRITE REJECTED — {reason}")
        return {"status": "rejected", "reason": reason}

    now_iso = datetime.now(timezone.utc).isoformat()

    try:
        db  = get_mongo_db()
        col = db["global_memory"]

        # Filter = natural primary key (user + category + key)
        filter_doc = {
            "user_id":    user_id,
            "category":   category,
            "memory_key": memory_key.strip(),
        }

        # Update = set all fields, always refreshing last_updated
        update_doc = {
            "$set": {
                "user_id":      user_id,
                "category":     category,
                "memory_key":   memory_key.strip(),
                "memory_value": memory_value,
                "last_updated": now_iso,
            }
        }

        result = col.update_one(filter_doc, update_doc, upsert=True)

        action = "created" if result.upserted_id else "updated"
        print(
            f"[GlobalStore] Memory {action} — "
            f"category={category}, key={memory_key}, "
            f"value='{memory_value[:60]}...'"
            if len(memory_value) > 60
            else f"[GlobalStore] Memory {action} — "
                 f"category={category}, key={memory_key}, value='{memory_value}'"
        )
        return {"status": "saved", "action": action, "reason": None}

    except Exception as e:
        err = f"MongoDB write failed: {e}"
        print(f"[GlobalStore] WRITE ERROR — {err}")
        return {"status": "rejected", "reason": err}
