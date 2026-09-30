import logging
from typing import List
from llama_index.core.schema import Document
from data_ingestion.models import ChunkMetadata

logger = logging.getLogger(__name__)

class BaseLoader:
    def __init__(self, file_path: str):
        self.file_path = file_path
        
    def load(self) -> List[Document]:
        raise NotImplementedError("Subclasses must implement the load method")
