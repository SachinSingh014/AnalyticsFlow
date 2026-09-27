import os
import sys
import sqlite3
import json
import logging
from typing import List, Dict, Any

# Ensure project root is in python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.connections import get_mongo_db

logging.basicConfig(level=logging.INFO, format="[SyncScript] %(levelname)s: %(message)s")

SQLITE_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data_ingestion", "storage", "database", "metadata.db"
)

def sync_metadata():
    """
    Reads 'READY' datasets from the local ingestion SQLite database
    and upserts their extracted metadata into the central MongoDB instance.
    """
    if not os.path.exists(SQLITE_DB_PATH):
        logging.error(f"SQLite database not found at {SQLITE_DB_PATH}")
        return

    # 1. Connect to SQLite
    try:
        sqlite_conn = sqlite3.connect(SQLITE_DB_PATH)
        sqlite_conn.row_factory = sqlite3.Row
        cursor = sqlite_conn.cursor()
    except Exception as e:
        logging.error(f"Failed to connect to SQLite: {e}")
        return

    # 2. Connect to MongoDB
    try:
        mongo_db = get_mongo_db()
        mongo_col = mongo_db["dataset_metadata"]
    except Exception as e:
        logging.error(f"Failed to connect to MongoDB: {e}")
        return

    # 3. Fetch READY datasets from SQLite
    cursor.execute("SELECT * FROM datasets WHERE status = 'READY'")
    rows = cursor.fetchall()
    
    if not rows:
        logging.info("No 'READY' datasets found in SQLite to sync.")
        return

    synced_count = 0
    for row in rows:
        dataset_id = row['dataset_id']
        name = row['name']
        source_type = row['source_type']
        
        # Parse JSON fields safely
        try:
            rag_ref = json.loads(row['rag_reference']) if row['rag_reference'] else None
            meta_ref = json.loads(row['dataset_metadata']) if 'dataset_metadata' in row.keys() and row['dataset_metadata'] else None
        except Exception as e:
            logging.warning(f"Failed to parse JSON for dataset {dataset_id}: {e}")
            continue
            
        # Construct the MongoDB document
        # The main system expects 'filename', 'dataset_id', etc. 
        # Using the exact structure from the SQLite metadata dict if available.
        mongo_doc = meta_ref if meta_ref else {}
        
        # Ensure critical top-level fields are present
        mongo_doc['dataset_id'] = dataset_id
        mongo_doc['filename'] = name
        mongo_doc['rag_reference'] = rag_ref
        mongo_doc['source_type'] = source_type
        mongo_doc['updated_at'] = row['updated_at']

        # 4. Upsert into MongoDB
        try:
            mongo_col.update_one(
                {"dataset_id": dataset_id},
                {"$set": mongo_doc},
                upsert=True
            )
            synced_count += 1
            logging.info(f"Successfully synced metadata for '{name}' ({dataset_id})")
        except Exception as e:
            logging.error(f"Failed to upsert {dataset_id} into MongoDB: {e}")

    logging.info(f"Sync complete. {synced_count}/{len(rows)} datasets successfully updated in MongoDB.")
    sqlite_conn.close()

if __name__ == "__main__":
    sync_metadata()
