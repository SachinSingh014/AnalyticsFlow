from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime
import json

class DatasetModel(BaseModel):
    dataset_id: str
    name: str
    source_type: str
    status: str = "UPLOADING"
    rag_reference: Optional[Dict[str, Any]] = None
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
