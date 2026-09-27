import pytest
import os
from data_ingestion.pipeline import ingest
from data_ingestion.database import metadata_db
from data_ingestion.vector_store.qdrant_store import LocalQdrantBackend
import io
import sys
from data_ingestion.scripts.inspect_vectors import inspect_vectors

@pytest.fixture(scope="module")
def setup_dataset():
    metadata_db.clear_database()
    qdrant = LocalQdrantBackend()
    qdrant.reset_collection()
    qdrant.close()
    
    fixture_path = os.path.join(os.path.dirname(__file__), "fixtures", "sample.pdf")
    res = ingest(fixture_path)
    
    # get document id
    ds = metadata_db.get_dataset(res['dataset_id'])
    docs = metadata_db.get_documents_by_dataset(res['dataset_id'])
    doc_id = docs[0].document_id if docs else "N/A"
    
    yield res['dataset_id'], doc_id

def test_inspect_vectors(setup_dataset):
    dataset_id, document_id = setup_dataset
    
    # Capture print output
    captured_output = io.StringIO()
    sys.stdout = captured_output
    try:
        inspect_vectors(dataset_id=dataset_id, limit=5)
    finally:
        sys.stdout = sys.__stdout__
        
    output = captured_output.getvalue()
    
    # Assertions
    assert "Collection: dataset_chunks" in output
    assert f"Dataset ID: {dataset_id}" in output
    assert f"Document ID: {document_id}" in output
    assert "Vector Dimension: 1024" in output
    assert "Revenue: 2024" in output  # from the chunk text
    assert "Payload:" in output
