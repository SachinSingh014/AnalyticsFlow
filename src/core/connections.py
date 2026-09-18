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
