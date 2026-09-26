import os
import pandas as pd
import pytest
from data_ingestion.models import TabularDatasetMetadata, DocumentDatasetMetadata
from data_ingestion.processing.dataset_metadata_extractor import extract_dataset_metadata
from pydantic import ValidationError

def test_tabular_metadata_extraction(tmp_path):
    csv_file = tmp_path / "test.csv"
    df = pd.DataFrame({
        "col1": [1, 2, 3],
        "col2": ["A", "B", "C"]
    })
    df.to_csv(csv_file, index=False)
    
    metadata = extract_dataset_metadata(str(csv_file), "ds_1", "test.csv")
    
    assert isinstance(metadata, TabularDatasetMetadata)
    assert metadata.data_type == "structured_tabular"
    assert metadata.structural_metadata.row_count == 3
    assert metadata.structural_metadata.column_count == 2
    assert "col1" in metadata.structural_metadata.columns
    assert "col2" in metadata.structural_metadata.columns
    assert metadata.semantic_metadata.sample_values["col1"] == [1, 2, 3]

def test_document_metadata_extraction(tmp_path):
    txt_file = tmp_path / "test.txt"
    txt_file.write_text("Hello world this is a test document.", encoding='utf-8')
    
    metadata = extract_dataset_metadata(str(txt_file), "ds_2", "test.txt")
    
    assert isinstance(metadata, DocumentDatasetMetadata)
    assert metadata.data_type == "unstructured_document"
    assert metadata.structural_metadata.word_count == 7
    assert metadata.structural_metadata.file_size_kb == os.path.getsize(str(txt_file)) // 1024

def test_pydantic_validation():
    # Should fail due to missing fields
    with pytest.raises(ValidationError):
        TabularDatasetMetadata(
            dataset_id="ds_1",
            filename="test.csv",
            file_path="path/to/test.csv",
            data_type="unstructured_document", # Wrong type
            structural_metadata={},
            semantic_metadata={}
        )
