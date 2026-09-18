import pytest
import os
from data_ingestion.pipeline import ingest
from data_ingestion.scripts.reset_store import metadata_db, LocalQdrantBackend
from data_ingestion.config import DATABASE_PATH, QDRANT_PATH

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample.txt")

@pytest.fixture(autouse=True)
def setup_teardown():
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()
    yield
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()

def test_persistence_paths():
    result = ingest(FIXTURE_PATH)
    assert result["status"] == "SUCCESS"
    
    # Check SQLite DB exists
    assert os.path.exists(DATABASE_PATH)
    assert os.path.getsize(DATABASE_PATH) > 0
    
    # Check Qdrant path exists
    assert os.path.exists(QDRANT_PATH)
    
    # Check if LocalQdrantBackend can retrieve collection info
    backend = LocalQdrantBackend()
    info = backend.get_collection_info()
    assert info is not None
