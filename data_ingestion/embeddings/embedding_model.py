from llama_index.core import Settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from data_ingestion.config import EMBEDDING_MODEL

# We will initialize this lazily so it doesn't load model immediately on import
_embedding_model = None

def get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        print(f"Loading local embedding model: {EMBEDDING_MODEL} (this may take a moment on first run)...")
        _embedding_model = HuggingFaceEmbedding(model_name=EMBEDDING_MODEL)
        Settings.embed_model = _embedding_model
    return _embedding_model

def configure_global_settings():
    get_embedding_model()
