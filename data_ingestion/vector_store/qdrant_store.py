import qdrant_client
from llama_index.vector_stores.qdrant import QdrantVectorStore
from data_ingestion.config import QDRANT_PATH

_qdrant_client_instance = None

def close_qdrant_client():
    global _qdrant_client_instance
    if _qdrant_client_instance is not None:
        try:
            _qdrant_client_instance.close()
        except Exception:
            pass
        _qdrant_client_instance = None

class LocalQdrantBackend:
    def __init__(self, collection_name: str = "dataset_chunks"):
        global _qdrant_client_instance
        self.collection_name = collection_name
        if _qdrant_client_instance is None:
            _qdrant_client_instance = qdrant_client.QdrantClient(path=str(QDRANT_PATH))
        self.client = _qdrant_client_instance
        self.vector_store = QdrantVectorStore(client=self.client, collection_name=self.collection_name)
        
    def get_vector_store(self) -> QdrantVectorStore:
        return self.vector_store
    
    def close(self):
        close_qdrant_client()
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
    
    def reset_collection(self):
        """Warning: This completely deletes the collection."""
        try:
            self.client.delete_collection(self.collection_name)
        except Exception as e:
            print(f"Error resetting collection (might not exist): {e}")

    def get_collection_info(self):
        try:
            return self.client.get_collection(self.collection_name)
        except Exception:
            return None
