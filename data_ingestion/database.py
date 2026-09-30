import sqlite3
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from data_ingestion.config import DATABASE_PATH
from data_ingestion.models import DatasetModel, DocumentModel, DataObjectModel

class MetadataDatabase:
    def __init__(self, db_path: str = str(DATABASE_PATH)):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Create datasets table
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS datasets (
                dataset_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                source_type TEXT NOT NULL,
                status TEXT NOT NULL,
                rag_reference TEXT,
                dataset_metadata TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            ''')
            
            # Migration check: add dataset_metadata column if it doesn't exist
            cursor.execute("PRAGMA table_info(datasets)")
            columns = [info['name'] for info in cursor.fetchall()]
            if 'dataset_metadata' not in columns:
                cursor.execute("ALTER TABLE datasets ADD COLUMN dataset_metadata TEXT")
            
            # Create documents table
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                dataset_id TEXT NOT NULL,
                file_name TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                file_hash TEXT NOT NULL,
                original_path TEXT NOT NULL,
                document_version INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(dataset_id) REFERENCES datasets(dataset_id)
            )
            ''')
            
            # Create data_objects table
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS data_objects (
                data_object_id TEXT PRIMARY KEY,
                dataset_id TEXT NOT NULL,
                document_id TEXT NOT NULL,
                object_type TEXT NOT NULL,
                object_name TEXT NOT NULL,
                source_ref TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY(dataset_id) REFERENCES datasets(dataset_id),
                FOREIGN KEY(document_id) REFERENCES documents(document_id)
            )
            ''')
            
            conn.commit()

    def insert_dataset(self, dataset: DatasetModel):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            rag_ref = json.dumps(dataset.rag_reference) if dataset.rag_reference else None
            meta_ref = json.dumps(dataset.dataset_metadata) if dataset.dataset_metadata else None
            cursor.execute('''
            INSERT INTO datasets (dataset_id, name, source_type, status, rag_reference, dataset_metadata, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (dataset.dataset_id, dataset.name, dataset.source_type, dataset.status, rag_ref, meta_ref, dataset.created_at, dataset.updated_at))
            conn.commit()

    def get_dataset(self, dataset_id: str) -> Optional[DatasetModel]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM datasets WHERE dataset_id = ?", (dataset_id,))
            row = cursor.fetchone()
            if row:
                rag_ref = json.loads(row['rag_reference']) if row['rag_reference'] else None
                meta_ref = json.loads(row['dataset_metadata']) if 'dataset_metadata' in row.keys() and row['dataset_metadata'] else None
                return DatasetModel(
                    dataset_id=row['dataset_id'],
                    name=row['name'],
                    source_type=row['source_type'],
                    status=row['status'],
                    rag_reference=rag_ref,
                    dataset_metadata=meta_ref,
                    created_at=row['created_at'],
                    updated_at=row['updated_at']
                )
        return None

    def update_dataset_status(self, dataset_id: str, status: str, rag_reference: Optional[Dict[str, Any]] = None, dataset_metadata: Optional[Dict[str, Any]] = None):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            
            updates = ["status = ?", "updated_at = ?"]
            params = [status, now]
            
            if rag_reference is not None:
                updates.append("rag_reference = ?")
                params.append(json.dumps(rag_reference))
                
            if dataset_metadata is not None:
                    
                updates.append("dataset_metadata = ?")
                params.append(json.dumps(dataset_metadata))
                
            query = f"UPDATE datasets SET {', '.join(updates)} WHERE dataset_id = ?"
            params.append(dataset_id)
            
            cursor.execute(query, tuple(params))
            conn.commit()

    def insert_document(self, doc: DocumentModel):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
            INSERT INTO documents (document_id, dataset_id, file_name, file_type, file_size, file_hash, original_path, document_version, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (doc.document_id, doc.dataset_id, doc.file_name, doc.file_type, doc.file_size, doc.file_hash, doc.original_path, doc.document_version, doc.created_at))
            conn.commit()
            
    def get_document_by_hash(self, file_hash: str) -> Optional[DocumentModel]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM documents WHERE file_hash = ?", (file_hash,))
            row = cursor.fetchone()
            if row:
                return DocumentModel(**dict(row))
        return None
        
    def get_documents_by_dataset(self, dataset_id: str) -> List[DocumentModel]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM documents WHERE dataset_id = ?", (dataset_id,))
            rows = cursor.fetchall()
            return [DocumentModel(**dict(row)) for row in rows]

    def insert_data_object(self, obj: DataObjectModel):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
            INSERT INTO data_objects (data_object_id, dataset_id, document_id, object_type, object_name, source_ref, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (obj.data_object_id, obj.dataset_id, obj.document_id, obj.object_type, obj.object_name, obj.source_ref, obj.status))
            conn.commit()

    def get_data_objects_by_dataset(self, dataset_id: str) -> List[DataObjectModel]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM data_objects WHERE dataset_id = ?", (dataset_id,))
            rows = cursor.fetchall()
            return [DataObjectModel(**dict(row)) for row in rows]

    def clear_database(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM data_objects")
            cursor.execute("DELETE FROM documents")
            cursor.execute("DELETE FROM datasets")
            conn.commit()

# Singleton instance
metadata_db = MetadataDatabase()
