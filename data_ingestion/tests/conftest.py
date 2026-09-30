import os
import tempfile
import atexit
import shutil

# Create a temporary directory for tests
TEST_TEMP_DIR = tempfile.mkdtemp(prefix="rag_test_")

# Force storage to a temp directory before ANY other imports in the test suite
os.environ["RAG_STORAGE_DIR"] = TEST_TEMP_DIR

from data_ingestion.vector_store.qdrant_store import close_qdrant_client

def cleanup():
    try:
        close_qdrant_client()
    except Exception:
        pass
        
    try:
        shutil.rmtree(TEST_TEMP_DIR)
    except Exception:
        pass

atexit.register(cleanup)
