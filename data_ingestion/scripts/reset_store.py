import shutil
from data_ingestion.config import UPLOADS_DIR, DATABASE_PATH, TEMP_DIR, LOGS_DIR
from data_ingestion.database import metadata_db
from data_ingestion.vector_store.qdrant_store import LocalQdrantBackend

def main():
    print("WARNING: This will delete all RAG data, SQLite metadata, and Qdrant vectors.")
    confirm = input("Are you sure? (y/n): ")
    if confirm.lower() != 'y':
        print("Aborted.")
        return
        
    print("Resetting Qdrant collection...")
    try:
        qdrant = LocalQdrantBackend()
        try:
            qdrant.reset_collection()
            print("Qdrant collection deleted.")
        finally:
            qdrant.close()
    except Exception as e:
        print(f"Failed to reset Qdrant: {e}")
        
    print("Clearing SQLite database...")
    try:
        metadata_db.clear_database()
        print("SQLite database cleared.")
    except Exception as e:
        print(f"Failed to clear SQLite: {e}")
        
    print("Note: Original files in local storage were NOT deleted, as per requirements.")
    print("Store reset complete.")

if __name__ == "__main__":
    main()
