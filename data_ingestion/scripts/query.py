import sys
import argparse
from data_ingestion.retrieval import query
from data_ingestion.vector_store.qdrant_store import close_qdrant_client

def main():
    parser = argparse.ArgumentParser(description="Query the RAG system.")
    parser.add_argument("query", help="The question to ask")
    parser.add_argument("--dataset_id", help="Filter by dataset ID", default=None)
    parser.add_argument("--top_k", help="Number of results to retrieve", type=int, default=3)
    parser.add_argument("--similarity_threshold", help="Minimum similarity score", type=float, default=0.60)
    
    args = parser.parse_args()
    
    print("Loading models and vector store...")
    
    print(f"\nQuery:\n{args.query}\n")
    print("Retrieved Results:\n")
    
    import json
    
    try:
        nodes = query(text=args.query, dataset_id=args.dataset_id, top_k=args.top_k, similarity_threshold=args.similarity_threshold)
        
        if not nodes:
            if args.dataset_id:
                print(f"No relevant information found in dataset {args.dataset_id}.")
            else:
                print("No relevant information found.")
            return

        for i, node in enumerate(nodes, 1):
            page_or_sheet = node.metadata.get('page_number', node.metadata.get('sheet_name', 'N/A'))
            
            result_obj = {
                "score": node.get_score(),
                "dataset_id": node.metadata.get('dataset_id', 'N/A'),
                "document_id": node.metadata.get('document_id', 'N/A'),
                "data_object_id": node.metadata.get('data_object_id', 'N/A'),
                "file_name": node.metadata.get('file_name', 'N/A'),
                "page": page_or_sheet,
                "chunk_index": i - 1,
                "text": node.text,
                "relevance_signals": node.metadata.get('relevance_signals', {})
            }
            print(json.dumps(result_obj, indent=2))
    finally:
        close_qdrant_client()

if __name__ == "__main__":
    main()
