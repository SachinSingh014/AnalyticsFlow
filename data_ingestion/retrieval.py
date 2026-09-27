import logging
from typing import List, Optional

from llama_index.core import VectorStoreIndex
from llama_index.core.vector_stores import ExactMatchFilter, MetadataFilters
from llama_index.core.schema import NodeWithScore

from data_ingestion.embeddings.embedding_model import configure_global_settings
from data_ingestion.vector_store.qdrant_store import LocalQdrantBackend
from data_ingestion.relevance import calculate_hybrid_score

logger = logging.getLogger(__name__)

def query(text: str, dataset_id: Optional[str] = None, top_k: int = 5, similarity_threshold: float = 0.60) -> List[NodeWithScore]:
    """
    Retrieve nodes relevant to the query text.
    
    Args:
        text (str): The query string.
        dataset_id (str | None): If provided, filters results to only include chunks from this dataset.
        top_k (int): Number of top results to retrieve.
        similarity_threshold (float): Minimum similarity score for a chunk to be considered relevant.
        
    Returns:
        List[NodeWithScore]: The retrieved nodes.
    """
    configure_global_settings()
    qdrant_backend = LocalQdrantBackend()
    vector_store = qdrant_backend.get_vector_store()
    
    index = VectorStoreIndex.from_vector_store(vector_store)
    
    filters = None
    if dataset_id is not None:
        filters = MetadataFilters(filters=[ExactMatchFilter(key="dataset_id", value=dataset_id)])
        
    retriever = index.as_retriever(similarity_top_k=top_k, filters=filters)
    results = retriever.retrieve(text)
    
    # Calculate hybrid score for each chunk
    final_results = []
    for r in results:
        if r.get_score() is None:
            continue
        
        signals = calculate_hybrid_score(text, r.text, r.get_score())
        r.score = signals["hybrid_score"]
        r.node.metadata["relevance_signals"] = signals
        
        if r.score >= similarity_threshold:
            final_results.append(r)
            
    # Sort by hybrid score descending
    final_results.sort(key=lambda x: x.score, reverse=True)
    return final_results
