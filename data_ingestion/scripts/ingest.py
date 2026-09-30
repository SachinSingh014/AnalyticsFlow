import sys
import argparse
from data_ingestion.pipeline import ingest
from data_ingestion.vector_store.qdrant_store import close_qdrant_client

def main():
    parser = argparse.ArgumentParser(description="Ingest a file into the RAG system.")
    parser.add_argument("file_path", help="Path to the file to ingest (.txt, .pdf, .xlsx)")
    
    args = parser.parse_args()
    
    try:
        result = ingest(args.file_path)
        print("\n=== Ingestion Result ===")
        print(f"Status: {result.get('status')}")
        print(f"Dataset ID: {result.get('dataset_id')}")
        if result.get("reason"):
            print(f"Reason: {result.get('reason')}")
        if result.get("rag_reference"):
            print(f"Chunks Indexed: {result['rag_reference'].get('chunk_count')}")
    except Exception as e:
        print(f"Error during ingestion: {e}")
        sys.exit(1)
    finally:
        close_qdrant_client()

if __name__ == "__main__":
    main()
