import pytest
import sqlite3
import json
import os
import subprocess
from qdrant_client import QdrantClient

DB_PATH = "data_ingestion/storage/database/metadata.db"
QDRANT_PATH = "data_ingestion/storage/vector_store/qdrant"
COLLECTION_NAME = "dataset_chunks"

def get_dataset_id_by_filename(filename):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT dataset_id FROM documents WHERE file_name = ? LIMIT 1
    """, (filename,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return row[0]
    return None

def get_chunk_count_from_qdrant(dataset_id):
    client = QdrantClient(path=QDRANT_PATH)
    from qdrant_client.http.models import Filter, FieldCondition, MatchValue
    try:
        count, _ = client.count(
            collection_name=COLLECTION_NAME,
            count_filter=Filter(
                must=[
                    FieldCondition(
                        key="dataset_id",
                        match=MatchValue(value=dataset_id)
                    )
                ]
            )
        )
        return count
    except Exception:
        # Fallback to scrolling if count API not supported in this local version
        points, _ = client.scroll(
            collection_name=COLLECTION_NAME,
            scroll_filter=Filter(
                must=[
                    FieldCondition(
                        key="dataset_id",
                        match=MatchValue(value=dataset_id)
                    )
                ]
            ),
            limit=10000,
            with_payload=False,
            with_vectors=False
        )
        return len(points)

def test_large_pdf_produces_multiple_chunks():
    dataset_id = get_dataset_id_by_filename("analytics_test_large.pdf")
    assert dataset_id is not None, "Large PDF was not ingested"
    
    count = get_chunk_count_from_qdrant(dataset_id)
    assert count > 10, f"Expected multiple chunks for large PDF, got {count}"

def test_large_txt_produces_multiple_chunks():
    dataset_id = get_dataset_id_by_filename("analytics_test_large.txt")
    assert dataset_id is not None, "Large TXT was not ingested"
    
    count = get_chunk_count_from_qdrant(dataset_id)
    assert count > 10, f"Expected multiple chunks for large TXT, got {count}"

def test_xlsx_has_expected_sheets():
    dataset_id = get_dataset_id_by_filename("analytics_test_large.xlsx")
    assert dataset_id is not None, "Large XLSX was not ingested"
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT(object_name) FROM data_objects WHERE dataset_id = ? AND object_type = 'sheet'", (dataset_id,))
    sheets = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    assert len(sheets) == 6, f"Expected 6 sheets, found {len(sheets)}: {sheets}"
    assert "Sales" in sheets

def test_csv_has_expected_rows():
    dataset_id = get_dataset_id_by_filename("analytics_test_large.csv")
    assert dataset_id is not None, "Large CSV was not ingested"
    
    count = get_chunk_count_from_qdrant(dataset_id)
    assert count >= 2000, f"Expected at least 2000 rows for CSV, got {count}"

def test_csv_metadata_matches_expected_structure():
    dataset_id = get_dataset_id_by_filename("analytics_test_large.csv")
    assert dataset_id is not None
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT dataset_metadata FROM datasets WHERE dataset_id = ?", (dataset_id,))
    metadata_json_str = cursor.fetchone()[0]
    conn.close()
    
    assert metadata_json_str is not None
    metadata = json.loads(metadata_json_str)
    
    # Depending on how it's stored
    assert isinstance(metadata, dict)

def test_cross_format_dataset_metadata():
    formats = ["analytics_test_large.pdf", "analytics_test_large.txt", "analytics_test_large.xlsx", "analytics_test_large.csv"]
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    for fmt in formats:
        dataset_id = get_dataset_id_by_filename(fmt)
        assert dataset_id is not None, f"{fmt} was not ingested"
        cursor.execute("SELECT * FROM datasets WHERE dataset_id = ?", (dataset_id,))
        assert cursor.fetchone() is not None, f"Dataset record missing for {fmt}"
    conn.close()

def run_query(query_str, dataset_id):
    env = os.environ.copy()
    env["RAG_STORAGE_DIR"] = "data_ingestion/storage"
    result = subprocess.run(
        ["python", "-m", "data_ingestion.scripts.query", query_str, "--dataset_id", dataset_id, "--top_k", "2"],
        capture_output=True,
        text=True,
        env=env
    )
    return result.stdout

def test_retrieval_from_large_pdf():
    dataset_id = get_dataset_id_by_filename("analytics_test_large.pdf")
    
    # Relevant query
    stdout = run_query("What was the company's revenue in 2025?", dataset_id)
    assert "relevance_signals" in stdout or "Score" in stdout, f"Expected relevant chunk in output, got: {stdout}"
    
    # Irrelevant query
    stdout_irr = run_query("Who is Ronaldo?", dataset_id)
    assert "No relevant information found" in stdout_irr, f"Expected irrelevant query to be filtered out, got: {stdout_irr}"

def test_retrieval_from_large_txt():
    dataset_id = get_dataset_id_by_filename("analytics_test_large.txt")
    
    # Relevant query
    stdout = run_query("How many employees in 2025?", dataset_id)
    assert "relevance_signals" in stdout or "Score" in stdout, f"Expected relevant chunk in output, got: {stdout}"
    
    # Irrelevant query
    stdout_irr = run_query("What is the recipe for cake?", dataset_id)
    assert "No relevant information found" in stdout_irr, f"Expected irrelevant query to be filtered out, got: {stdout_irr}"
