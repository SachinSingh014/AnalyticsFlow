# Data Ingestion Layer for RAG

This module provides an end-to-end, completely **on-device** Data Ingestion Layer for the Multi-Agent Data Analytics project. It manages the loading, chunking, embedding, and storage of documents, ensuring robust metadata tracking without relying on external cloud APIs or databases.

## Key Features

1. **100% On-Device execution**: No external APIs or cloud dependencies are required for ingestion and storage.
2. **Supported Formats**: `.txt`, `.pdf`, `.xls`, `.xlsx`.
3. **SQLite Metadata Store**: Tracks datasets, documents, and data objects (like individual Excel sheets).
4. **Qdrant Vector Database**: A local, persistent vector store holding chunk embeddings for retrieval.
5. **Local File Storage**: Immutable copy of ingested files stored by document ID.
6. **Duplicate Detection**: SHA-256 hash checking prevents duplicate vectors for the same file content.
7. **Local Embeddings**: Defaults to `BAAI/bge-m3` using HuggingFace.

## Directory Structure
```text
data_ingestion/
├── config.py              # Central configuration management
├── database.py            # SQLite interaction logic
├── exceptions.py          # Custom RAG ingestion exceptions
├── models.py              # Pydantic data models
├── pipeline.py            # Main entry point for ingest logic
├── embeddings/            # Embedding model loader
├── loaders/               # Parsers for Text, PDF, Excel
├── processing/            # Chunker, Metadata enrichment, Normalizer
├── scripts/               # CLI utilities (ingest, query, inspect, reset)
├── storage/               # File persistence and vector store DB wrappers
├── vector_store/          # Qdrant client connection
└── tests/                 # Unit and integration tests
```

## Setup & Installation

Dependencies are listed in the project `requirements.txt`. Install them using:
```bash
pip install -r requirements.txt
```

## Usage

### 1. Ingestion
To ingest a new document:
```bash
python data_ingestion/scripts/ingest.py path/to/your/file.pdf
```
This will parse the file, generate embeddings, and store them locally.

### 2. Querying
To query the ingested RAG knowledge base:
```bash
python data_ingestion/scripts/query.py "What is the revenue for Q1?"
```

### 3. Inspection
To view metadata for a specific dataset ID:
```bash
python data_ingestion/scripts/inspect_dataset.py dataset_xxxxxxxx
```

### 4. Reset
To completely wipe all SQLite metadata, vector collections, and restart fresh (original files in storage are kept):
```bash
python data_ingestion/scripts/reset_store.py
```

## Note on Architecture
- **Immutable Storage**: Uploaded files are copied into a local blob folder. They are not altered.
- **RAG Responsibility**: The RAG layer's job is purely to retrieve text contexts. It does not replace deterministic analytics via Agents.
