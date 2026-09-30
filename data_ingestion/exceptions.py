class RAGIngestionError(Exception):
    """Base exception for RAG ingestion failures."""
    pass

class UnsupportedFileTypeError(RAGIngestionError):
    """Raised when an unsupported file type is provided."""
    pass

class FileParsingError(RAGIngestionError):
    """Raised when parsing a document fails."""
    pass

class DatabaseError(RAGIngestionError):
    """Raised when SQLite operations fail."""
    pass

class VectorStoreError(RAGIngestionError):
    """Raised when Qdrant operations fail."""
    pass

class EmbeddingError(RAGIngestionError):
    """Raised when generating embeddings fails."""
    pass
