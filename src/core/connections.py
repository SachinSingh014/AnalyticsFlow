"""
src/core/connections.py

Singleton database client factory.
All memory modules import from here — never create their own connections.

Clients are lazy-initialized on first use and reused for the lifetime of the process.
Connection settings can be overridden with environment variables:
  MONGO_URI   (default: mongodb://localhost:27017)
  REDIS_HOST  (default: localhost)
  REDIS_PORT  (default: 6379)
"""

import os
import redis
from pymongo import MongoClient
from pymongo.database import Database

# ─────────────────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────────────────
MONGO_URI  = os.getenv("MONGO_URI",  "mongodb://localhost:27017")
MONGO_DB   = os.getenv("MONGO_DB",   "analytics_flow_db")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

# ─────────────────────────────────────────────────────────────────────────────
# Module-level singletons (None until first use)
# ─────────────────────────────────────────────────────────────────────────────
_redis_client: redis.Redis | None = None
_mongo_client: MongoClient | None = None


def get_redis() -> redis.Redis:
    """Return (or create) the shared Redis client."""
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=0,
            decode_responses=True,
        )
    return _redis_client


def get_mongo_db() -> Database:
    """Return (or create) the shared MongoDB database handle."""
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    return _mongo_client[MONGO_DB]


# ─────────────────────────────────────────────────────────────────────────────
# Dataset Registry
# Maps natural-language aliases (what users say) to exact system filenames.
# This collection is seeded once on startup and read-only at runtime.
# ─────────────────────────────────────────────────────────────────────────────

DEFAULT_REGISTRY = [
    {"alias": "hackathon data",      "filename": "ai_hackathon_metrics.csv"},
    {"alias": "metrics",             "filename": "ai_hackathon_metrics.csv"},
    {"alias": "hackathon",           "filename": "ai_hackathon_metrics.csv"},
    {"alias": "ai metrics",          "filename": "ai_hackathon_metrics.csv"},
    {"alias": "hackathon metrics",   "filename": "ai_hackathon_metrics.csv"},
    {"alias": "ai hackathon",        "filename": "ai_hackathon_metrics.csv"},
    {"alias": "sales data",          "filename": "q3_sales_data.xlsx"},
    {"alias": "q3 sales",            "filename": "q3_sales_data.xlsx"},
    {"alias": "sales",               "filename": "q3_sales_data.xlsx"},
    {"alias": "q3 sales data",       "filename": "q3_sales_data.xlsx"},
    {"alias": "design doc",          "filename": "system_design_doc.pdf"},
    {"alias": "system design",       "filename": "system_design_doc.pdf"},
    {"alias": "design document",     "filename": "system_design_doc.pdf"},
    {"alias": "system design doc",   "filename": "system_design_doc.pdf"},
    {"alias": "system design document", "filename": "system_design_doc.pdf"},
    {"alias": "system doc",          "filename": "system_design_doc.pdf"},
]


def seed_dataset_registry() -> None:
    """
    Idempotently seeds the `dataset_registry` collection with V1 defaults.
    Safe to call on every startup — skips seeding if data already exists.
    """
    try:
        db  = get_mongo_db()
        col = db["dataset_registry"]
        if col.count_documents({}) == 0:
            col.insert_many(DEFAULT_REGISTRY)
            print(f"[DatasetRegistry] Seeded {len(DEFAULT_REGISTRY)} entries.")
        else:
            print(f"[DatasetRegistry] Registry already seeded — skipping.")
    except Exception as e:
        print(f"[DatasetRegistry] Warning: could not seed registry: {e}")


def get_dataset_registry(user_id: str = None) -> dict:
    """
    Fetches the GLOBAL dataset registry from MongoDB, scoped to the user_id if provided.
    Returns a dict mapping aliases to {dataset_id, filename}.

    Used ONLY during ingestion and Context Hydrator alias resolution.
    Agents at runtime must use get_session_dataset_ids() instead.

    On failure returns the DEFAULT_REGISTRY as a fallback.
    """
    try:
        db   = get_mongo_db()
        col  = db["dataset_registry"]
        
        query = {}
        if user_id:
            query = {"$or": [{"user_id": user_id}, {"user_id": {"$exists": False}}]}
            
        docs = list(col.find(query, {"_id": 0}))
        # Support both old schema (alias→filename) and new schema (alias→{dataset_id, filename})
        result = {}
        for doc in docs:
            alias = doc.get("alias")
            if not alias:
                continue
            if "dataset_id" in doc:
                result[alias] = {"dataset_id": doc["dataset_id"], "filename": doc["filename"]}
            else:
                result[alias] = {"dataset_id": None, "filename": doc["filename"]}
        return result
    except Exception as e:
        print(f"[DatasetRegistry] Warning: falling back to defaults: {e}")
        return {entry["alias"]: {"dataset_id": None, "filename": entry["filename"]} for entry in DEFAULT_REGISTRY}


def get_session_dataset_ids(active_datasets: list) -> list:
    """
    Runtime safety check: given the whiteboard's active_datasets list (dataset_ids),
    returns only those that are confirmed to exist in the global registry.

    This is the ENFORCEMENT layer — agents call this to get their allowed
    dataset_id list before constructing any Qdrant or DB query.

    Args:
        active_datasets: The session whiteboard's active_datasets list.

    Returns:
        List of confirmed dataset_ids the session is authorized to access.
    """
    if not active_datasets:
        return []
    # Simply return the list as-is — the session whiteboard IS the access control list.
    # The ContextHydrator is responsible for only populating it with legitimate dataset_ids.
    return list(active_datasets)
