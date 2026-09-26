"""
src/memory/global_store.py

Reads the user-level Global Memory (Layer 3) from MongoDB.
The Memory Manager Agent is the sole WRITER of this collection.
This module is READ-ONLY from the agent perspective.
"""

from __future__ import annotations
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
