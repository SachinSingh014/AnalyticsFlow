# AnalyticsFlow — Data Ingestion & RAG Guide

This README documents how to use the AnalyticsFlow data-ingestion and RAG subsystem from the Windows PowerShell terminal.

## Supported file formats

| Format | Extension | Processing path |
|---|---|---|
| PDF | `.pdf` | Document parsing → chunking → BGE-M3 embeddings → Qdrant |
| Text | `.txt` | Text loading → chunking → BGE-M3 embeddings → Qdrant |
| Word | `.doc` | Word parsing/conversion → chunking → BGE-M3 embeddings → Qdrant |
| Word | `.docx` | Word parsing → chunking → BGE-M3 embeddings → Qdrant |
| Excel | `.xls` / `.xlsx` | Tabular loading → metadata/Data Objects → analysis/RAG pipeline |
| CSV | `.csv` | Tabular loading → metadata/Data Objects → analysis/RAG pipeline |

The ingestion pipeline also performs SHA-256 duplicate detection and registers datasets/documents/data objects in the project's storage layer.

---

## 1. Start from the project root

Run all `python -m ...` commands from the directory that contains the `data_ingestion` package.

Example:

```powershell
cd "D:\Codes\Final_Year\DataAnalysisAgent-main"
```

Check your location:

```powershell
pwd
```

You should see the project root, for example:

```text
D:\Codes\Final_Year\DataAnalysisAgent-main
```

> **Important:** Do not run `python -m data_ingestion...` while your current directory is `data_ingestion\` itself. Running from inside that folder can cause `ModuleNotFoundError: No module named 'data_ingestion'`.

---

## 2. Ingest a PDF

```powershell
python -m data_ingestion.scripts.ingest "D:\Codes\Final_Year\DataAnalysisAgent-main\data_ingestion\tests\fixtures\sample.pdf"
```

Example successful result:

```text
=== Ingestion Result ===
Status: SUCCESS
Dataset ID: dataset_f5cbbfc0
Chunks Indexed: 1
```

Save the `Dataset ID`. You will use it for dataset-specific retrieval and vector inspection.

---

## 3. Ingest a TXT file

```powershell
python -m data_ingestion.scripts.ingest "D:\Codes\Final_Year\DataAnalysisAgent-main\data_ingestion\tests\fixtures\analytics_test_large.txt"
```

For a large TXT file, multiple chunks should normally be generated. The exact count depends on the configured chunking strategy and document size.

---

## 4. Ingest a DOCX file

```powershell
python -m data_ingestion.scripts.ingest "D:\Codes\Final_Year\DataAnalysisAgent-main\data_ingestion\tests\fixtures\analytics_test_large.docx"
```

The Word pipeline extracts document content, metadata, sections/elements, then chunks and embeds the content into Qdrant.

---

## 5. Ingest a legacy DOC file

```powershell
python -m data_ingestion.scripts.ingest "D:\Codes\Final_Year\DataAnalysisAgent-main\data_ingestion\tests\fixtures\analytics_test_large.doc"
```

Both `.doc` and `.docx` use the document/RAG ingestion path.

---

## 6. Ingest an XLSX Excel file

```powershell
python -m data_ingestion.scripts.ingest "D:\Codes\Final_Year\DataAnalysisAgent-main\data_ingestion\tests\fixtures\analytics_test_large.xlsx"
```

Excel workbooks can contain multiple sheets. The ingestion pipeline creates tabular metadata/Data Objects for the workbook/sheets so downstream analytical tooling can use the structured data.

---

## 7. Ingest an XLS Excel file

```powershell
python -m data_ingestion.scripts.ingest "D:\Codes\Final_Year\DataAnalysisAgent-main\data_ingestion\tests\fixtures\sample.xls"
```

Use the actual `.xls` fixture path available in your repository.

---

## 8. Ingest a CSV file

```powershell
python -m data_ingestion.scripts.ingest "D:\Codes\Final_Year\DataAnalysisAgent-main\data_ingestion\tests\fixtures\analytics_test_large.csv"
```

CSV uses the same tabular metadata/Data Object model as Excel and the existing SHA-256 duplicate-detection path.

---

# 9. Duplicate detection

The ingestion pipeline computes a SHA-256 file hash before processing.

If the exact same file has already been ingested, the pipeline skips it:

```text
Status: SKIPPED
Reason: DUPLICATE
```

Example:

```text
File sample.pdf with hash ... already exists in dataset dataset_xxxxxxxx. Skipping ingestion.
```

This is expected behavior. Do not change duplicate detection just to re-run a test.

For development/testing, use the reset command below when you intentionally want a clean local store.

---

# 10. Reset the local ingestion store

Use this when you want to remove the local ingestion/vector state and ingest the same fixture again from scratch.

```powershell
python -m data_ingestion.scripts.reset_store
```

Then re-run your ingestion command.

> Use reset only for development/testing when you are intentionally clearing the local store.

---

# 11. Inspect dataset metadata

Use:

```powershell
python -m data_ingestion.scripts.inspect_dataset
```

To see the command options:

```powershell
python -m data_ingestion.scripts.inspect_dataset --help
```

Dataset metadata is persisted in the application's metadata/database layer. Depending on the dataset type, metadata includes fields such as:

### Tabular data

```text
row_count
column_count
columns
dtypes
sample_values
description
```

### Document data

```text
page_count
word_count
file_size_kb
key_sections
description
```

Use the dataset ID from the ingestion result to identify the dataset you are inspecting.

---

# 12. Run a semantic query against one dataset

The query CLI is:

```powershell
python -m data_ingestion.scripts.query "YOUR QUESTION" --dataset_id DATASET_ID
```

Example:

```powershell
python -m data_ingestion.scripts.query "What is this document about?" --dataset_id dataset_f5cbbfc0
```

Set the number of returned candidates with `--top_k`:

```powershell
python -m data_ingestion.scripts.query "What is this document about?" --dataset_id dataset_f5cbbfc0 --top_k 5
```

> **Important:** The CLI option is `--dataset_id` (underscore), not `--dataset-id` (hyphen).

---

# 13. Example document queries

For a PDF/TXT/DOC/DOCX dataset:

```powershell
python -m data_ingestion.scripts.query "What was the revenue in 2025?" --dataset_id dataset_f5cbbfc0 --top_k 5
```

For an analytical question:

```powershell
python -m data_ingestion.scripts.query "What was the revenue growth from 2024 to 2025?" --dataset_id dataset_f5cbbfc0 --top_k 5
```

The retriever should return evidence chunks that contain the underlying facts needed for the analysis.

For example, a chunk containing:

```text
Revenue: 2024: $10M 2025: $14M
```

can support a downstream calculation of:

```text
(14 - 10) / 10 × 100 = 40%
```

The retrieval CLI returns the evidence; it does not itself perform the final business calculation.

---

# 14. Test an irrelevant query

Example:

```powershell
python -m data_ingestion.scripts.query "Who is Ronaldo?" --dataset_id dataset_f5cbbfc0 --top_k 5
```

Expected behavior when the dataset contains no relevant evidence:

```text
No relevant information found in dataset dataset_f5cbbfc0.
```

Another example:

```powershell
python -m data_ingestion.scripts.query "What is the capital of India?" --dataset_id dataset_f5cbbfc0
```

The retriever should reject unrelated evidence rather than returning the nearest random chunk.

---

# 15. Hybrid relevance scoring

The retrieval layer uses hybrid relevance scoring rather than relying only on raw vector similarity.

The relevance calculation can use signals such as:

```text
semantic similarity
keyword/entity overlap
numeric overlap
analytical-term handling
unsupported-entity penalties
```

This is important for analytical questions where the operation word may not literally appear in the document.

For example:

```text
Question:
What was the revenue growth from 2024 to 2025?

Document chunk:
Revenue: 2024: $10M 2025: $14M
```

The query is still relevant even though the word `growth` is not in the chunk, because the evidence terms and numbers overlap.

---

# 16. Inspect stored chunks and Qdrant payload

Use the developer inspection utility:

```powershell
python -m data_ingestion.scripts.inspect_vectors --dataset_id dataset_f5cbbfc0 --limit 5
```

Example output:

```text
Collection: dataset_chunks

Point ID: e51b0e8b-f9c5-45a1-aec7-3f51c8564d2e
Dataset ID: dataset_f5cbbfc0
Document ID: doc_88a58525
Data Object ID: obj_9cb65667
File: sample.pdf
Page/Sheet: 1
Chunk Index: 0

Chunk:
Revenue: 2024: $10M 2025: $14M Employees: 2024: 120 2025: 160 Example Corporation

Vector Dimension: 1024

Payload:
{ ... }
```

This is the easiest way to inspect the actual human-readable chunks stored in Qdrant.

---

# 17. Inspect a specific document

You can filter the inspection utility by document ID:

```powershell
python -m data_ingestion.scripts.inspect_vectors --document_id doc_88a58525 --limit 10
```

You can combine dataset and document filters where supported by the script:

```powershell
python -m data_ingestion.scripts.inspect_vectors --dataset_id dataset_f5cbbfc0 --document_id doc_88a58525 --limit 10
```

---

# 18. What the Qdrant storage looks like

The local Qdrant storage is under the ingestion storage directory, for example:

```text
data_ingestion/
└── storage/
    └── vector_store/
        └── qdrant/
            └── collection/
                └── dataset_chunks/
                    └── storage.sqlite
```

The internal SQLite file is Qdrant's storage format. The `points` table may show the point as a `BLOB`.

Do **not** use DB Browser for SQLite to manually decode the `point` BLOB.

Instead use:

```powershell
python -m data_ingestion.scripts.inspect_vectors --dataset_id DATASET_ID --limit 10
```

This reads the stored points through the Qdrant API and prints the chunk text and payload in a human-readable form.

---

# 19. What is stored where?

## Application metadata

The application's metadata/database layer stores dataset/document/data-object information, including dataset metadata.

## Qdrant

The `dataset_chunks` collection stores the retrieval representation, including:

```text
chunk text
embedding vector
retrieval metadata/payload
```

Typical payload fields include:

```text
dataset_id
document_id
data_object_id
file_name
file_type
page_number / sheet information
chunk_index
```

---

# 20. Inspect command help

If you are unsure about the CLI syntax, always use `--help`.

### Ingest

```powershell
python -m data_ingestion.scripts.ingest --help
```

### Query

```powershell
python -m data_ingestion.scripts.query --help
```

### Inspect datasets

```powershell
python -m data_ingestion.scripts.inspect_dataset --help
```

### Inspect vectors/chunks

```powershell
python -m data_ingestion.scripts.inspect_vectors --help
```

### Reset

```powershell
python -m data_ingestion.scripts.reset_store --help
```

---

# 21. Run all ingestion tests

Run the complete ingestion test suite:

```powershell
pytest data_ingestion/tests/ -v
```

The current verified suite includes coverage for:

- PDF ingestion
- TXT ingestion
- DOC ingestion
- DOCX ingestion
- XLS/XLSX ingestion
- CSV ingestion
- metadata
- retrieval
- hybrid relevance
- vector inspection
- regression cases

The project currently has **34 passing ingestion tests** according to the latest Word-document verification run.

---

# 22. Recommended end-to-end manual test

For a new document, use this workflow:

### Step 1 — Ingest

```powershell
python -m data_ingestion.scripts.ingest "PATH_TO_FILE"
```

Copy the returned `Dataset ID`.

### Step 2 — Inspect metadata

```powershell
python -m data_ingestion.scripts.inspect_dataset
```

### Step 3 — Inspect chunks

```powershell
python -m data_ingestion.scripts.inspect_vectors --dataset_id DATASET_ID --limit 10
```

### Step 4 — Ask a relevant question

```powershell
python -m data_ingestion.scripts.query "YOUR RELEVANT QUESTION" --dataset_id DATASET_ID --top_k 5
```

### Step 5 — Ask an unrelated question

```powershell
python -m data_ingestion.scripts.query "Who is Ronaldo?" --dataset_id DATASET_ID --top_k 5
```

Expected:

```text
No relevant information found.
```

### Step 6 — Re-ingest the same file

```powershell
python -m data_ingestion.scripts.ingest "PATH_TO_FILE"
```

Expected:

```text
Status: SKIPPED
Reason: DUPLICATE
```

---

# 23. Troubleshooting

## Error: `No module named 'data_ingestion'`

Make sure you are in the project root:

```powershell
cd "D:\Codes\Final_Year\DataAnalysisAgent-main"
```

Then run the command again.

---

## Error: `table datasets has no column named dataset_metadata`

This indicates that an older SQLite schema is being used with the newer metadata model.

The database/schema migration implemented in the project should handle this. If you are intentionally resetting a development environment:

```powershell
python -m data_ingestion.scripts.reset_store
```

Then ingest the file again.

Do not delete production data just to clear a development error.

---

## Duplicate ingestion

If the file is skipped as a duplicate:

```text
Status: SKIPPED
Reason: DUPLICATE
```

this means the same file hash was already registered.

For development testing, reset the local store or use a different fixture/file.

---

## No relevant information found

If a question is unexpectedly rejected:

1. Inspect the stored chunk:

```powershell
python -m data_ingestion.scripts.inspect_vectors --dataset_id DATASET_ID --limit 10
```

2. Confirm the requested evidence actually exists in the document.
3. Confirm the question is scoped to the correct dataset.
4. Run the relevant retrieval test suite.

Do not immediately lower the relevance threshold without checking the retrieved evidence and relevance signals.

---

# 24. End-to-end architecture

```text
                    FILE INGESTION
                         │
        ┌────────────────┴────────────────┐
        │                                 │
   Documents                         Tabular Data
 PDF/TXT/DOC/DOCX                  CSV/XLS/XLSX
        │                                 │
        ↓                                 ↓
 Document parser                     Tabular loader
        │                                 │
        ↓                                 ↓
 Sections / elements                 Metadata / Data Objects
        │                                 │
        └──────────────┬──────────────────┘
                       ↓
                Dataset Registry
                       │
                       ↓
                Chunk / Indexing
                       │
                       ↓
                   BGE-M3
                       │
                       ↓
                 Qdrant
              `dataset_chunks`
                       │
                       ↓
              Hybrid Retrieval
                       │
                       ↓
              Relevant Evidence
```

The current CLI tools provide direct access to each important stage:

```text
Ingest:
python -m data_ingestion.scripts.ingest ...

Metadata:
python -m data_ingestion.scripts.inspect_dataset

Chunks / Qdrant:
python -m data_ingestion.scripts.inspect_vectors ...

Semantic retrieval:
python -m data_ingestion.scripts.query ...

Reset:
python -m data_ingestion.scripts.reset_store
```

---

## Quick command reference

```powershell
# Go to project root
cd "D:\Codes\Final_Year\DataAnalysisAgent-main"

# Ingest PDF
python -m data_ingestion.scripts.ingest "PATH_TO_FILE.pdf"

# Ingest TXT
python -m data_ingestion.scripts.ingest "PATH_TO_FILE.txt"

# Ingest DOC
python -m data_ingestion.scripts.ingest "PATH_TO_FILE.doc"

# Ingest DOCX
python -m data_ingestion.scripts.ingest "PATH_TO_FILE.docx"

# Ingest XLS
python -m data_ingestion.scripts.ingest "PATH_TO_FILE.xls"

# Ingest XLSX
python -m data_ingestion.scripts.ingest "PATH_TO_FILE.xlsx"

# Ingest CSV
python -m data_ingestion.scripts.ingest "PATH_TO_FILE.csv"

# Inspect metadata
python -m data_ingestion.scripts.inspect_dataset

# Query a dataset
python -m data_ingestion.scripts.query "YOUR QUESTION" --dataset_id DATASET_ID --top_k 5

# Inspect stored chunks
python -m data_ingestion.scripts.inspect_vectors --dataset_id DATASET_ID --limit 10

# Inspect a specific document
python -m data_ingestion.scripts.inspect_vectors --document_id DOCUMENT_ID --limit 10

# Run all ingestion tests
pytest data_ingestion/tests/ -v

# Reset local storage for development/testing
python -m data_ingestion.scripts.reset_store
```
