import pytest
import os
import sqlite3
from data_ingestion.pipeline import ingest
from data_ingestion.database import metadata_db
from qdrant_client import QdrantClient

@pytest.fixture
def fixtures_dir():
    return os.path.join(os.path.dirname(__file__), "fixtures")

@pytest.fixture
def docx_path(fixtures_dir):
    return os.path.join(fixtures_dir, "analytics_test_large.docx")

@pytest.fixture
def doc_path(fixtures_dir):
    return os.path.join(fixtures_dir, "analytics_test_large.doc")

def check_ingestion(file_path):
    # Ingest the file
    result = ingest(file_path)
    assert result["status"] == "SUCCESS"
    dataset_id = result["dataset_id"]
    
    # 1. Dataset registered
    ds = metadata_db.get_dataset(dataset_id)
    assert ds is not None
    assert ds.status == "READY"
    assert ds.source_type in ["docx", "doc"]
    
    # 2. Document registered
    docs = metadata_db.get_documents_by_dataset(dataset_id)
    assert len(docs) == 1
    doc = docs[0]
    assert doc.file_type in ["docx", "doc"]
    
    # 3. Data Object registered
    objs = metadata_db.get_data_objects_by_dataset(dataset_id)
    assert len(objs) == 1
    obj = objs[0]
    assert obj.object_type == "document"
    
    # 4. Dataset Metadata extracted
    conn = metadata_db._get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT dataset_metadata FROM datasets WHERE dataset_id = ?", (dataset_id,))
    row = cursor.fetchone()
    conn.close()
    assert row is not None
    assert row[0] is not None
    
    # 5. Qdrant storage
    from data_ingestion.vector_store.qdrant_store import LocalQdrantBackend
    qdrant = LocalQdrantBackend()
    client = qdrant.client
    count = client.count(
        collection_name=qdrant.collection_name,
        count_filter=None
    ).count
    assert count > 0

def test_docx_ingestion(docx_path):
    check_ingestion(docx_path)

def test_doc_ingestion(doc_path):
    check_ingestion(doc_path)
