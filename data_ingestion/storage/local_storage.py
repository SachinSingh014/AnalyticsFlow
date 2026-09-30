import os
import shutil
import hashlib
from pathlib import Path
from data_ingestion.config import UPLOADS_DIR

def calculate_file_hash(file_path: str) -> str:
    """Calculate SHA-256 hash of a file."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

class LocalStorageBackend:
    def __init__(self, base_dir: Path = UPLOADS_DIR):
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def store_original_file(self, source_path: str, document_id: str) -> str:
        """Copies the original file into the local storage immutably."""
        source = Path(source_path)
        if not source.exists() or not source.is_file():
            from data_ingestion.exceptions import RAGIngestionError
            raise RAGIngestionError(f"File not found: {source_path}")
            
        extension = source.suffix
        # Store as original file name or document_id
        # Let's keep the original file name in a document-specific directory to avoid collisions
        dest_dir = self.base_dir / document_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / source.name
        
        shutil.copy2(source_path, dest_path)
        return str(dest_path)
