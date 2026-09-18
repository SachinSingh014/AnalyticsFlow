import pytest
import os
from data_ingestion.pipeline import ingest
from data_ingestion.scripts.reset_store import metadata_db, LocalQdrantBackend

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample.txt")

@pytest.fixture(autouse=True)
def setup_teardown():
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()
    yield
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()

def test_duplicate_rejection():
    # 1. First ingest
    result1 = ingest(FIXTURE_PATH)
    assert result1["status"] == "SUCCESS"
    
    # 2. Second ingest of same file
    result2 = ingest(FIXTURE_PATH)
    assert result2["status"] == "SKIPPED"
    assert result2["reason"] == "DUPLICATE"
    
    # Check that there is only one document in the DB with this hash
    docs = metadata_db.get_documents_by_dataset(result1["dataset_id"])
    assert len(docs) == 1
    
    # Get all documents
    import sqlite3
    from data_ingestion.config import DATABASE_PATH
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT count(*) FROM documents")
    count = cursor.fetchone()[0]
    assert count == 1
    conn.close()
