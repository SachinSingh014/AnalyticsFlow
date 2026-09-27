import os
import pytest
from data_ingestion.pipeline import ingest
from data_ingestion.database import metadata_db
import pandas as pd

@pytest.fixture(scope="module")
def setup_csv(tmp_path_factory):
    # Create a dummy CSV fixture
    d = tmp_path_factory.mktemp("csv_fixtures")
    csv_file = d / "test.csv"
    
    df = pd.DataFrame({
        "Region": ["North", "South"],
        "Product": ["A", "B"],
        "Revenue": [1000, 2000]
    })
    df.to_csv(csv_file, index=False)
    
    # Ingest it
    res = ingest(str(csv_file))
    return res['dataset_id'], str(csv_file)

def test_csv_ingestion_success(setup_csv):
    dataset_id, file_path = setup_csv
    
    ds = metadata_db.get_dataset(dataset_id)
    assert ds is not None
    assert ds.source_type == "csv"
    assert ds.status == "READY"
    
def test_csv_metadata_structure(setup_csv):
    dataset_id, file_path = setup_csv
    
    ds = metadata_db.get_dataset(dataset_id)
    assert ds.dataset_metadata is not None
    
    meta = ds.dataset_metadata
    assert meta["data_type"] == "structured_tabular"
    assert "structural_metadata" in meta
    assert meta["structural_metadata"]["row_count"] == 2
    assert meta["structural_metadata"]["column_count"] == 3
    assert "Region" in meta["structural_metadata"]["columns"]
    
def test_csv_data_objects(setup_csv):
    dataset_id, file_path = setup_csv
    
    objs = metadata_db.get_data_objects_by_dataset(dataset_id)
    assert len(objs) == 1
    assert objs[0].object_type == "table"
