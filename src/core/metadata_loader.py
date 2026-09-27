"""
src/core/metadata_loader.py

Loads dataset metadata from the MongoDB `dataset_metadata` collection.
Used by the Supervisor Agent to inspect canonical column names and data types
before routing tasks — preventing hallucinated schema fields.
"""

import logging
from typing import Optional
from src.core.connections import get_mongo_db

logger = logging.getLogger(__name__)


def get_inverted_column_index(user_id: str = None) -> dict[str, list[str]]:
    """
    Builds a reverse lookup dictionary mapping normalized column names to the
    list of dataset filenames that contain them, scoped to user_id.

    Reads all documents in the MongoDB `dataset_metadata` collection.

    Returns:
        e.g. {"sales rep": ["q3_sales_data.xlsx"], "revenue": ["q3_sales_data.xlsx", "q4_sales_data.xlsx"]}
    """
    index: dict[str, list[str]] = {}
    try:
        db  = get_mongo_db()
        col = db["dataset_metadata"]
        
        query = {}
        if user_id:
            query = {"$or": [{"user_id": user_id}, {"user_id": {"$exists": False}}]}
            
        for doc in col.find(query, {"_id": 0, "filename": 1, "structural_metadata": 1}):
            dataset_file = doc.get("filename")
            if not dataset_file:
                continue
            columns = doc.get("structural_metadata", {}).get("columns", [])
            for col_name in columns:
                # Normalized form: lowercase, underscores → spaces
                col_normalized = col_name.lower().replace("_", " ")
                index.setdefault(col_normalized, []).append(dataset_file)
                # Also index the exact (raw) column name if different
                if col_name != col_normalized:
                    index.setdefault(col_name, []).append(dataset_file)
    except Exception as e:
        logger.warning(f"[MetadataLoader] Could not build inverted column index: {e}")
    return index


def load_dataset_metadata(filename: str) -> Optional[dict]:
    """
    Fetches the metadata document for a given dataset filename from MongoDB.

    Args:
        filename: The exact filename (e.g. "ai_hackathon_metrics.csv").

    Returns:
        The full metadata dict (matching the metadata_schema.md contract) or
        None if the document is not found or a connection error occurs.
    """
    try:
        db  = get_mongo_db()
        col = db["dataset_metadata"]
        doc = col.find_one({"filename": filename}, {"_id": 0})
        if doc:
            logger.debug(f"[MetadataLoader] Loaded metadata for '{filename}'.")
        else:
            logger.warning(f"[MetadataLoader] No metadata found for '{filename}'.")
        return doc
    except Exception as e:
        logger.warning(f"[MetadataLoader] Could not fetch metadata for '{filename}': {e}")
        return None


def format_metadata_for_prompt(filename: str, meta: dict) -> str:
    """
    Converts a metadata document into a compact, LLM-readable schema block.

    Returns a string like:
      File: ai_hackathon_metrics.csv
      Type: structured_tabular
      Columns: ['team_id', 'model_type', 'accuracy_score', 'latency_ms', 'framework']
      Data Types: {'team_id': 'object', 'model_type': 'object', ...}
      Sample Values: {'model_type': ['SLM', 'Transformer', 'LSTM'], ...}
    """
    lines = [f"File: {filename}"]

    data_type = meta.get("data_type", "unknown")
    lines.append(f"Type: {data_type}")

    structural = meta.get("structural_metadata", {})
    semantic   = meta.get("semantic_metadata", {})

    if data_type == "structured_tabular":
        columns = structural.get("columns", [])
        dtypes  = structural.get("dtypes", {})
        lines.append(f"Columns: {columns}")
        lines.append(f"Data Types: {dtypes}")
        sample = semantic.get("sample_values")
        if sample:
            lines.append(f"Sample Values: {sample}")

    elif data_type == "unstructured_document":
        page_count = structural.get("page_count")
        word_count = structural.get("word_count")
        key_sections = semantic.get("key_sections", [])
        if page_count:
            lines.append(f"Pages: {page_count}  Words: {word_count}")
        if key_sections:
            lines.append(f"Key Sections: {key_sections}")

    description = semantic.get("description")
    if description:
        lines.append(f"Description: {description}")

    return "\n".join(lines)
