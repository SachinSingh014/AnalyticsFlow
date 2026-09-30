import sqlite3
import pytest
from datetime import datetime
from data_ingestion.database import MetadataDatabase
from data_ingestion.models import DatasetModel

def test_fresh_database_has_dataset_metadata(tmp_path):
    db_path = tmp_path / "metadata.db"
    db = MetadataDatabase(str(db_path))
    
    with sqlite3.connect(str(db_path)) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(datasets)")
        columns = [row[1] for row in cursor.fetchall()]
        assert "dataset_metadata" in columns

def test_old_database_migration(tmp_path):
    db_path = tmp_path / "metadata.db"
    
    # Create old schema
    with sqlite3.connect(str(db_path)) as conn:
        cursor = conn.cursor()
        cursor.execute('''
        CREATE TABLE datasets (
            dataset_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            source_type TEXT NOT NULL,
            status TEXT NOT NULL,
            rag_reference TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        ''')
        conn.commit()
        
    # Initialize DB (should trigger migration)
    db = MetadataDatabase(str(db_path))
    
    # Check if column exists
    with sqlite3.connect(str(db_path)) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(datasets)")
        columns = [row[1] for row in cursor.fetchall()]
        assert "dataset_metadata" in columns

def test_dataset_insertion_and_reading_with_metadata(tmp_path):
    db_path = tmp_path / "metadata.db"
    db = MetadataDatabase(str(db_path))
    
    metadata_dict = {"key": "value"}
    
    ds = DatasetModel(
        dataset_id="ds_1",
        name="test_dataset",
        source_type="file",
        status="READY",
        dataset_metadata=metadata_dict,
        created_at=datetime.now().isoformat(),
        updated_at=datetime.now().isoformat()
    )
    
    db.insert_dataset(ds)
    
    read_ds = db.get_dataset("ds_1")
    assert read_ds is not None
    assert read_ds.dataset_metadata == metadata_dict
