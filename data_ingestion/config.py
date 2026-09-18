import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(os.getenv("RAG_STORAGE_DIR", "data_ingestion/storage"))

# Storage Paths
UPLOADS_DIR = BASE_DIR / "uploads" / "original"
DATABASE_PATH = BASE_DIR / "database" / "metadata.db"
QDRANT_PATH = BASE_DIR / "vector_store" / "qdrant"
TEMP_DIR = BASE_DIR / "temp"
LOGS_DIR = BASE_DIR / "logs"

# Ensure directories exist
for directory in [UPLOADS_DIR, DATABASE_PATH.parent, QDRANT_PATH, TEMP_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Embeddings
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")

# Chunking
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 1024))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 200))
