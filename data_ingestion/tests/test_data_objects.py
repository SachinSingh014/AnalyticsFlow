import pytest
import os
from data_ingestion.pipeline import ingest
from data_ingestion.scripts.reset_store import metadata_db, LocalQdrantBackend
from data_ingestion.models import DataObjectModel

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample.xlsx")

@pytest.fixture(autouse=True)
def setup_teardown():
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()
    yield
    metadata_db.clear_database()
    LocalQdrantBackend().reset_collection()

def test_data_objects_creation():
    result = ingest(FIXTURE_PATH)
    assert result["status"] == "SUCCESS"
    
    data_objects = metadata_db.get_data_objects_by_dataset(result["dataset_id"])
    assert len(data_objects) >= 1
    for obj in data_objects:
        assert type(obj) == DataObjectModel
        assert obj.dataset_id == result["dataset_id"]
        assert obj.status == "READY"
