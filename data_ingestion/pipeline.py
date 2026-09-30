import os
import uuid
import logging
from datetime import datetime
from typing import Dict, Any

from data_ingestion.embeddings.embedding_model import configure_global_settings
from data_ingestion.storage.local_storage import calculate_file_hash, LocalStorageBackend
from data_ingestion.database import metadata_db
from data_ingestion.models import DatasetModel, DocumentModel, DataObjectModel
from data_ingestion.loaders.text_loader import TextLoader
from data_ingestion.loaders.pdf_loader import PDFLoader
from data_ingestion.loaders.excel_loader import ExcelLoader
from data_ingestion.loaders.csv_loader import CSVLoader
from data_ingestion.loaders.word_loader import WordLoader
from data_ingestion.processing.normalizer import normalize_text
from data_ingestion.processing.chunker import get_chunker
from data_ingestion.processing.metadata import enrich_nodes_with_metadata
from data_ingestion.vector_store.qdrant_store import LocalQdrantBackend
from data_ingestion.exceptions import UnsupportedFileTypeError, FileParsingError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_loader(file_path: str):
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".txt":
        return TextLoader(file_path)
    elif ext == ".pdf":
        return PDFLoader(file_path)
    elif ext in [".doc", ".docx"]:
        return WordLoader(file_path)
    elif ext in [".xls", ".xlsx"]:
        return ExcelLoader(file_path)
    elif ext == ".csv":
        return CSVLoader(file_path)
    else:
        raise UnsupportedFileTypeError(f"Unsupported file type: {ext}")

def generate_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"

def ingest(file_path: str) -> Dict[str, Any]:
    logger.info(f"Starting ingestion for: {file_path}")
    
    # 1. Validate file
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
        
    file_name = os.path.basename(file_path)
    file_type = os.path.splitext(file_path)[1].lower().lstrip('.')
    file_size = os.path.getsize(file_path)
    
    # 2. Calculate Hash
    file_hash = calculate_file_hash(file_path)
    logger.info(f"File hash: {file_hash}")
    
    # Check for duplicates
    existing_doc = metadata_db.get_document_by_hash(file_hash)
    if existing_doc:
        logger.warning(f"File {file_name} with hash {file_hash} already exists in dataset {existing_doc.dataset_id}. Skipping ingestion.")
        return {"status": "SKIPPED", "reason": "DUPLICATE", "dataset_id": existing_doc.dataset_id}
        
    # Initialize global settings (embedding model)
    configure_global_settings()
    
    # 3. Register Dataset
    dataset_id = generate_id("dataset")
    now = datetime.now().isoformat()
    dataset = DatasetModel(
        dataset_id=dataset_id,
        name=file_name,
        source_type=file_type,
        status="UPLOADING",
        created_at=now,
        updated_at=now
    )
    metadata_db.insert_dataset(dataset)
    logger.info(f"Registered dataset: {dataset_id}")
    
    try:
        # 4 & 5. Store file & Register Document
        document_id = generate_id("doc")
        storage = LocalStorageBackend()
        stored_path = storage.store_original_file(file_path, document_id)
        
        doc = DocumentModel(
            document_id=document_id,
            dataset_id=dataset_id,
            file_name=file_name,
            file_type=file_type,
            file_size=file_size,
            file_hash=file_hash,
            original_path=stored_path,
            created_at=now
        )
        metadata_db.insert_document(doc)
        logger.info(f"Stored file and registered document: {document_id}")
        
        metadata_db.update_dataset_status(dataset_id, "PROCESSING")
        
        # 6 & 7. Load and Parse
        loader = get_loader(stored_path)
        try:
            documents = loader.load()
        except Exception as e:
            raise FileParsingError(f"Failed to parse {file_name}: {e}")
            
        logger.info(f"Loaded {len(documents)} document pieces.")
        
        # Normalize text
        for d in documents:
            d.set_content(normalize_text(d.get_content()))
            
        # 8. Create Data Objects
        data_objects = {}
        if file_type in ['xls', 'xlsx']:
            # Create a data object per sheet
            for d in documents:
                sheet_name = d.metadata.get('sheet_name', 'Unknown')
                if sheet_name not in data_objects:
                    obj_id = generate_id("obj")
                    data_obj = DataObjectModel(
                        data_object_id=obj_id,
                        dataset_id=dataset_id,
                        document_id=document_id,
                        object_type="sheet",
                        object_name=sheet_name,
                        source_ref=document_id,
                        status="READY"
                    )
                    metadata_db.insert_data_object(data_obj)
                    data_objects[sheet_name] = data_obj
                d.metadata['data_object_id'] = data_objects[sheet_name].data_object_id
        elif file_type == 'csv':
            # Single tabular data object for the CSV
            obj_id = generate_id("obj")
            data_obj = DataObjectModel(
                data_object_id=obj_id,
                dataset_id=dataset_id,
                document_id=document_id,
                object_type="table",
                object_name=file_name,
                source_ref=document_id,
                status="READY"
            )
            metadata_db.insert_data_object(data_obj)
            for d in documents:
                d.metadata['data_object_id'] = obj_id
        else:
            # Single data object for whole file
            obj_id = generate_id("obj")
            data_obj = DataObjectModel(
                data_object_id=obj_id,
                dataset_id=dataset_id,
                document_id=document_id,
                object_type="document",
                object_name=file_name,
                source_ref=document_id,
                status="READY"
            )
            metadata_db.insert_data_object(data_obj)
            for d in documents:
                d.metadata['data_object_id'] = obj_id

        # 9 & 10. Chunk Content
        chunker = get_chunker()
        nodes = chunker.get_nodes_from_documents(documents)
        logger.info(f"Generated {len(nodes)} chunks.")
        
        # 11. Generate Metadata
        metadata_base = {
            "dataset_id": dataset_id,
            "document_id": document_id,
            "file_name": file_name,
            "file_type": file_type
        }
        nodes = enrich_nodes_with_metadata(nodes, metadata_base)
        
        # 12 & 13. Embed and Store in Qdrant
        if nodes:
            qdrant_backend = LocalQdrantBackend()
            vector_store = qdrant_backend.get_vector_store()
            
            # Using LlamaIndex VectorStore directly to add nodes
            # It requires embeddings to be set on nodes before adding if add() is used directly
            # Instead of manually calling embedding model, we can use VectorStoreIndex which handles it
            from llama_index.core import VectorStoreIndex
            from llama_index.core.storage.storage_context import StorageContext
            
            storage_context = StorageContext.from_defaults(vector_store=vector_store)
            VectorStoreIndex(nodes=nodes, storage_context=storage_context)
            
            logger.info("Stored chunks and embeddings in Qdrant.")
            
            rag_reference = {
                "vector_store": "qdrant_local",
                "collection": qdrant_backend.collection_name,
                "document_count": 1,
                "chunk_count": len(nodes),
                "embedding_model": os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3"),
                "status": "READY"
            }
        else:
            rag_reference = None
            logger.warning("No nodes generated to store in Qdrant.")
            
        # 13b. Generate DatasetMetadata
        from data_ingestion.processing.dataset_metadata_extractor import extract_dataset_metadata
        dataset_metadata_obj = extract_dataset_metadata(stored_path, dataset_id, file_name)
        dataset_metadata_dict = dataset_metadata_obj.model_dump() if dataset_metadata_obj else None

        # 14 & 15. Update RAG Reference and Mark READY
        metadata_db.update_dataset_status(dataset_id, "READY", rag_reference, dataset_metadata_dict)
        logger.info(f"Ingestion completed for dataset {dataset_id}")
        return {"status": "SUCCESS", "dataset_id": dataset_id, "rag_reference": rag_reference}

    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        metadata_db.update_dataset_status(dataset_id, "FAILED")
        raise e
