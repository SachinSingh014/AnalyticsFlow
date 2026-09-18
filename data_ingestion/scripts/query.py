import sys
import argparse
from data_ingestion.retrieval import query
from data_ingestion.vector_store.qdrant_store import close_qdrant_client

def main():
    parser = argparse.ArgumentParser(description="Query the RAG system.")
    parser.add_argument("query", help="The question to ask")
    parser.add_argument("--dataset_id", help="Filter by dataset ID", default=None)
    parser.add_argument("--top_k", help="Number of results to retrieve", type=int, default=3)
    
    args = parser.parse_args()
    
    print("Loading models and vector store...")
    
    print(f"\nQuery:\n{args.query}\n")
    print("Retrieved Results:\n")
    
    try:
        nodes = query(text=args.query, dataset_id=args.dataset_id, top_k=args.top_k)
        
        if not nodes:
            print("No results found.")
            return

        for i, node in enumerate(nodes, 1):
            print(f"{i}.")
            print(f"Score: {node.get_score()}")
            print(f"Document ID: {node.metadata.get('document_id', 'N/A')}")
            print(f"Dataset ID: {node.metadata.get('dataset_id', 'N/A')}")
            print(f"Data Object ID: {node.metadata.get('data_object_id', 'N/A')}")
            print(f"Page/Sheet: {node.metadata.get('page_number', node.metadata.get('sheet_name', 'N/A'))}")
            print(f"File Name: {node.metadata.get('file_name', 'N/A')}")
            print(f"Chunk:\n{node.text}\n")
            print("-" * 40)
    finally:
        close_qdrant_client()

if __name__ == "__main__":
    main()
