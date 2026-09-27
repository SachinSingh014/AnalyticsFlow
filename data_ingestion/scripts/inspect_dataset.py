import argparse
import json
from data_ingestion.database import metadata_db

def main():
    parser = argparse.ArgumentParser(description="Inspect a dataset in the SQLite DB.")
    parser.add_argument("dataset_id", help="The ID of the dataset to inspect")
    
    args = parser.parse_args()
    
    dataset = metadata_db.get_dataset(args.dataset_id)
    if not dataset:
        print(f"Dataset {args.dataset_id} not found.")
        return
        
    documents = metadata_db.get_documents_by_dataset(args.dataset_id)
    data_objects = metadata_db.get_data_objects_by_dataset(args.dataset_id)
    
    print("\n" + "=" * 40)
    print(f"Dataset ID: {dataset.dataset_id}")
    print(f"Name: {dataset.name}")
    print(f"Source Type: {dataset.source_type}")
    print(f"Status: {dataset.status}")
    print("=" * 40)
    
    print("\nDocuments:")
    for d in documents:
        print(f"  - ID: {d.document_id}")
        print(f"    File: {d.file_name} ({d.file_type})")
        print(f"    Path: {d.original_path}")
        print(f"    Hash: {d.file_hash}")
        
    print("\nData Objects:")
    for obj in data_objects:
        print(f"  - {obj.data_object_id} ({obj.object_type}: {obj.object_name}) - Status: {obj.status}")
        
    print("\nRAG Reference:")
    if dataset.rag_reference:
        rag = dataset.rag_reference
        print(f"  Vector Store: {rag.get('vector_store')}")
        print(f"  Collection: {rag.get('collection')}")
        print(f"  Chunk Count: {rag.get('chunk_count')}")
        print(f"  Embedding Model: {rag.get('embedding_model')}")
        print(f"  Status: {rag.get('status')}")
    else:
        print("  None")
        
    print("\nDataset Metadata:")
    if dataset.dataset_metadata:
        print(json.dumps(dataset.dataset_metadata, indent=2))
    else:
        print("  None")
        
    print("=" * 40 + "\n")

if __name__ == "__main__":
    main()
