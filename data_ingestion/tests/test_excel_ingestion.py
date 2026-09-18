import pytest
import os
from data_ingestion.pipeline import ingest
from data_ingestion.scripts.reset_store import metadata_db, LocalQdrantBackend

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample.xlsx")

@pytest.fixture(autouse=True)
def setup_teardown():
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()
    yield
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()

def test_excel_ingestion():
    result = ingest(FIXTURE_PATH)
    assert result["status"] == "SUCCESS"
    
    # Check that data object is created per sheet
    data_objects = metadata_db.get_data_objects_by_dataset(result["dataset_id"])
    assert len(data_objects) >= 1
    assert data_objects[0].object_name == "Sales" # As created in fixture
