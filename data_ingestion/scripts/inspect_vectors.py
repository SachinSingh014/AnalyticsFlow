import argparse
import json
from qdrant_client import models
from data_ingestion.vector_store.qdrant_store import LocalQdrantBackend, close_qdrant_client

def inspect_vectors(dataset_id=None, document_id=None, limit=10):
    backend = LocalQdrantBackend()
    client = backend.client
    collection_name = backend.collection_name
    
    print(f"Collection: {collection_name}\n")
    
    must_conditions = []
    if dataset_id:
        must_conditions.append(
            models.FieldCondition(
                key="dataset_id",
                match=models.MatchValue(value=dataset_id)
            )
        )
    if document_id:
        must_conditions.append(
            models.FieldCondition(
                key="document_id",
                match=models.MatchValue(value=document_id)
            )
        )
        
    q_filter = models.Filter(must=must_conditions) if must_conditions else None
    
    records, _ = client.scroll(
        collection_name=collection_name,
        scroll_filter=q_filter,
        limit=limit,
        with_payload=True,
        with_vectors=True
    )
    
    for record in records:
        print(f"Point ID: {record.id}")
        
        # In llama_index, payload is usually flat or contains _node_content
        payload = record.payload or {}
        
        d_id = payload.get("dataset_id", "N/A")
        doc_id = payload.get("document_id", "N/A")
        obj_id = payload.get("data_object_id", "N/A")
        f_name = payload.get("file_name", "N/A")
        
        page_or_sheet = payload.get("page_number") or payload.get("sheet_name") or "N/A"
        chunk_idx = payload.get("chunk_index", "N/A")
        
        text = payload.get("text", payload.get("text_representation", ""))
        
        # If llama_index stores it inside _node_content
        if "_node_content" in payload:
            try:
                node_content = json.loads(payload["_node_content"])
                if not text:
                    text = node_content.get("text", "")
                meta = node_content.get("metadata", {})
                if "document_id" in meta:
                    doc_id = meta["document_id"]
                if "dataset_id" in meta:
                    d_id = meta["dataset_id"]
                if "data_object_id" in meta:
                    obj_id = meta["data_object_id"]
            except Exception:
                pass
                
        print(f"Dataset ID: {d_id}")
        print(f"Document ID: {doc_id}")
        print(f"Data Object ID: {obj_id}")
        print(f"File: {f_name}")
        print(f"Page/Sheet: {page_or_sheet}")
        print(f"Chunk Index: {chunk_idx}\n")
        
        print(f"Chunk:\n{text}\n")
        
        # Dimensions
        dim = len(record.vector) if record.vector else "No vector"
        print(f"Vector Dimension: {dim}\n")
        
        print(f"Payload:\n{json.dumps(payload, indent=2)}\n")
        print("-" * 60 + "\n")

    close_qdrant_client()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect vectors in local Qdrant collection")
    parser.add_argument("--dataset_id", help="Filter by dataset_id", default=None)
    parser.add_argument("--document_id", help="Filter by document_id", default=None)
    parser.add_argument("--limit", type=int, default=10, help="Number of records to fetch")
    
    args = parser.parse_args()
    inspect_vectors(args.dataset_id, args.document_id, args.limit)
