# Metadata Schema Architecture

This format ensures that structured files (CSV, Excel) expose their strict Pandas definitions, while unstructured files (Word, PDF) expose their document geometry, allowing the Supervisor to intelligently read the context before routing tasks.

## 1. The Metadata Object Format (JSON / Pydantic Schema)

### For Structured Data (CSV / Excel):

```json
{
  "dataset_id": "ai_hackathon_metrics",
  "filename": "ai_hackathon_metrics.csv",
  "file_path": "data_ingestion/data/mock/ai_hackathon_metrics.csv",
  "data_type": "structured_tabular",
  "structural_metadata": {
    "row_count": 200,
    "column_count": 5,
    "columns": ["team_id", "model_type", "accuracy_score", "latency_ms", "framework"],
    "dtypes": {
      "team_id": "object",
      "model_type": "object",
      "accuracy_score": "float64",
      "latency_ms": "float64",
      "framework": "object"
    }
  },
  "semantic_metadata": {
    "description": "AI hackathon team performance metrics, including model type, accuracy, latency, and framework.",
    "sample_values": {
      "model_type": ["SLM", "Transformer", "LSTM"],
      "framework": ["TensorFlow", "scikit-learn", "JAX"]
    }
  }
}
```

### For Unstructured Data (PDF / Word):

```json
{
  "dataset_id": "system_design_doc",
  "filename": "system_design_doc.pdf",
  "file_path": "data_ingestion/data/mock/system_design_doc.pdf",
  "data_type": "unstructured_document",
  "structural_metadata": {
    "page_count": 12,
    "word_count": 3450,
    "file_size_kb": 1024
  },
  "semantic_metadata": {
    "description": "Technical system architecture documentation.",
    "key_sections": ["1. Introduction", "2. Data Ingestion Pipeline", "3. Agent Orchestration"]
  }
}
```
