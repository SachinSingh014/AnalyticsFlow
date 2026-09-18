import pytest
import os
from llama_index.core import VectorStoreIndex
from data_ingestion.pipeline import ingest
from data_ingestion.scripts.reset_store import metadata_db, LocalQdrantBackend
from data_ingestion.embeddings.embedding_model import configure_global_settings

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample.txt")

@pytest.fixture(autouse=True)
def setup_teardown():
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()
    yield
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()

def test_retrieval_flow():
    # 1. Ingest
    result = ingest(FIXTURE_PATH)
    assert result["status"] == "SUCCESS"
    dataset_id = result["dataset_id"]
    
    # 2. Query
    from data_ingestion.retrieval import query
    
    nodes = query("production-quality RAG", dataset_id=dataset_id, top_k=1)
    
    assert len(nodes) > 0
    assert "production-quality" in nodes[0].get_content()
    
    # Verify metadata is retrieved
    assert "dataset_id" in nodes[0].metadata
    assert nodes[0].metadata["dataset_id"] == dataset_id
