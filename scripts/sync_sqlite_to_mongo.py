import os
import sys
import sqlite3
import json
import logging
import re
from typing import List, Dict, Any

# Ensure project root is in python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from src.core.connections import get_mongo_db

try:
    from langchain_groq import ChatGroq
    from langchain_core.messages import HumanMessage
except ImportError:
    ChatGroq = None

logging.basicConfig(level=logging.INFO, format="[SyncScript] %(levelname)s: %(message)s")

SQLITE_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data_ingestion", "storage", "database", "metadata.db"
)

def generate_aliases(filename: str, description: str) -> List[str]:
    """
    Generates semantic aliases for a file using an LLM.
    Falls back to simple deterministic parsing if the LLM fails or is unavailable.
    """
    base_name = os.path.splitext(filename)[0]
    aliases = [base_name, base_name.replace("_", " ")]
    
    if not ChatGroq:
        return aliases

    try:
        api_key = os.environ.get("GROQ_API_KEY_SUPERVISOR") or os.environ.get("GROQ_API_KEY_INTERACTION")
        if not api_key:
            return aliases
            
        llm = ChatGroq(
            model="openai/gpt-oss-20b",
            temperature=0.0,
            api_key=api_key,
        )
        
        prompt = f"""You are a metadata assistant. Based on this filename and description, output a JSON array of 3-5 short, natural language aliases that a user might use to refer to this document in chat. Do not output markdown, just the raw JSON array.
Filename: {filename}
Description: {description}

Example: ["travel policy", "travel limits document", "employee policy"]
"""
        response = llm.invoke([HumanMessage(content=prompt)])
        
        match = re.search(r'\[.*\]', response.content, re.DOTALL)
        if match:
            llm_aliases = json.loads(match.group(0))
            if isinstance(llm_aliases, list):
                aliases.extend([str(a) for a in llm_aliases])
                
    except Exception as e:
        logging.warning(f"LLM alias generation failed for {filename}, using baseline: {e}")
        
    # Clean, lower, and deduplicate
    return list(set(a.lower().strip() for a in aliases if a.strip()))


def sync_metadata():
    """
    Reads 'READY' datasets from the local ingestion SQLite database
    and upserts their extracted metadata into the central MongoDB instance.
    Also automatically generates and updates the dataset_registry with aliases.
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
        registry_col = mongo_db["dataset_registry"]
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
            logging.info(f"Successfully synced metadata for '{name}' ({dataset_id})")
            
            # 5. Automatically Generate & Register Aliases
            desc = ""
            if isinstance(mongo_doc.get("semantic_metadata"), dict):
                desc = mongo_doc["semantic_metadata"].get("description", "")
                
            aliases = generate_aliases(name, desc)
            
            # Clear old aliases for this file
            registry_col.delete_many({"filename": name})
            
            # Insert new aliases
            registry_docs = [{"alias": a, "filename": name, "dataset_id": dataset_id} for a in aliases]
            if registry_docs:
                registry_col.insert_many(registry_docs)
                logging.info(f"Registered {len(aliases)} aliases for '{name}': {aliases}")
                
            synced_count += 1
            
        except Exception as e:
            logging.error(f"Failed to upsert {dataset_id} into MongoDB: {e}")

    logging.info(f"Sync complete. {synced_count}/{len(rows)} datasets successfully updated in MongoDB.")
    sqlite_conn.close()

if __name__ == "__main__":
    sync_metadata()
