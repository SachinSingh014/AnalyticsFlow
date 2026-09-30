from typing import Optional, Dict, Any, List, Literal, Union, Annotated
from pydantic import BaseModel, Field
from datetime import datetime
import json

class TabularStructuralMetadata(BaseModel):
    row_count: int
    column_count: int
    columns: List[str]
    dtypes: Dict[str, str]

class TabularSemanticMetadata(BaseModel):
    description: str
    sample_values: Dict[str, List[Any]]

class DocumentStructuralMetadata(BaseModel):
    page_count: int
    word_count: int
    file_size_kb: int

class DocumentSemanticMetadata(BaseModel):
    description: str
    key_sections: List[str]

class TabularDatasetMetadata(BaseModel):
    dataset_id: str
    filename: str
    file_path: str
    data_type: Literal["structured_tabular"]
    structural_metadata: TabularStructuralMetadata
    semantic_metadata: TabularSemanticMetadata

class DocumentDatasetMetadata(BaseModel):
    dataset_id: str
    filename: str
    file_path: str
    data_type: Literal["unstructured_document"]
    structural_metadata: DocumentStructuralMetadata
    semantic_metadata: DocumentSemanticMetadata

DatasetMetadata = Annotated[Union[TabularDatasetMetadata, DocumentDatasetMetadata], Field(discriminator="data_type")]

class DatasetModel(BaseModel):
    dataset_id: str
    name: str
    source_type: str
    status: str = "UPLOADING"
    rag_reference: Optional[Dict[str, Any]] = None
    dataset_metadata: Optional[Dict[str, Any]] = None
    created_at: str
    updated_at: str

class DocumentModel(BaseModel):
    document_id: str
    dataset_id: str
    file_name: str
    file_type: str
    file_size: int
    file_hash: str
    original_path: str
    document_version: int = 1
    created_at: str

class DataObjectModel(BaseModel):
    data_object_id: str
    dataset_id: str
    document_id: str
    object_type: str
    object_name: str
    source_ref: str
    status: str = "PROCESSING"

class ChunkMetadata(BaseModel):
    file_name: str
    file_type: str
    dataset_id: str
    document_id: str
    data_object_id: str
    object_type: str = ""
    sheet_name: str = ""
    chunk_index: int = 0
    page_number: int = -1
    row_start: int = -1
    row_end: int = -1
