import pytest
import os
from data_ingestion.pipeline import ingest
from data_ingestion.scripts.reset_store import metadata_db, LocalQdrantBackend

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample.txt")

@pytest.fixture(autouse=True)
def setup_teardown():
    # Setup
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()
    yield
    # Teardown
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()

def test_text_ingestion():
    result = ingest(FIXTURE_PATH)
    assert result["status"] == "SUCCESS"
    assert "dataset_id" in result
    assert result["rag_reference"] is not None
    assert result["rag_reference"]["chunk_count"] > 0
