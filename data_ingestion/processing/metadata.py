from typing import List, Dict, Any
from llama_index.core.schema import TextNode
from data_ingestion.models import ChunkMetadata

def enrich_nodes_with_metadata(nodes: List[TextNode], metadata_base: Dict[str, Any]) -> List[TextNode]:
    """Injects database references and metadata into LlamaIndex nodes."""
    for i, node in enumerate(nodes):
        node.metadata.update(metadata_base)
        if "chunk_index" not in node.metadata:
            node.metadata["chunk_index"] = i
            
        # Ensure metadata contains string/int/float types for Qdrant
        clean_metadata = {}
        for k, v in node.metadata.items():
            if isinstance(v, (str, int, float, bool)):
                clean_metadata[k] = v
            else:
                clean_metadata[k] = str(v)
        node.metadata = clean_metadata
    return nodes
