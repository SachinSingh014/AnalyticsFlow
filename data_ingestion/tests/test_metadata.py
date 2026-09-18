import pytest
from llama_index.core.schema import TextNode
from data_ingestion.processing.metadata import enrich_nodes_with_metadata

def test_metadata_enrichment():
    nodes = [TextNode(text="Test chunk 1"), TextNode(text="Test chunk 2")]
    base_metadata = {"dataset_id": "ds_123", "file_name": "test.txt", "file_type": "txt"}
    
    enriched = enrich_nodes_with_metadata(nodes, base_metadata)
    
    assert len(enriched) == 2
    assert enriched[0].metadata["dataset_id"] == "ds_123"
    assert enriched[0].metadata["chunk_index"] == 0
    assert enriched[1].metadata["chunk_index"] == 1
    
    # Check typing (should all be primitive for Qdrant)
    for k, v in enriched[0].metadata.items():
        assert type(v) in [str, int, float, bool]
