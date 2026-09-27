import os
import pandas as pd
from typing import Optional, Dict, List, Any
from data_ingestion.models import (
    DatasetMetadata,
    TabularDatasetMetadata,
    TabularStructuralMetadata,
    TabularSemanticMetadata,
    DocumentDatasetMetadata,
    DocumentStructuralMetadata,
    DocumentSemanticMetadata
)

def extract_tabular_metadata(file_path: str, dataset_id: str, filename: str) -> TabularDatasetMetadata:
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".csv":
        df = pd.read_csv(file_path)
    elif ext in [".xls", ".xlsx"]:
        df = pd.read_excel(file_path)
    else:
        raise ValueError(f"Unsupported tabular format: {ext}")
        
    row_count = len(df)
    column_count = len(df.columns)
    columns = list(df.columns)
    dtypes = {str(k): str(v) for k, v in df.dtypes.items()}
    
    sample_values = {}
    for col in columns:
        sample_values[col] = df[col].dropna().unique()[:3].tolist()
        
    structural = TabularStructuralMetadata(
        row_count=row_count,
        column_count=column_count,
        columns=columns,
        dtypes=dtypes
    )
    
    # More descriptive generation based on actual column names
    col_str = ", ".join(columns[:5])
    description = f"Tabular dataset '{filename}' containing {row_count} rows and {column_count} columns. Key columns include: {col_str}."
    
    semantic = TabularSemanticMetadata(
        description=description,
        sample_values=sample_values
    )
    
    return TabularDatasetMetadata(
        dataset_id=dataset_id,
        filename=filename,
        file_path=file_path,
        data_type="structured_tabular",
        structural_metadata=structural,
        semantic_metadata=semantic
    )

def extract_document_metadata(file_path: str, dataset_id: str, filename: str) -> DocumentDatasetMetadata:
    ext = os.path.splitext(file_path)[1].lower()
    file_size_kb = os.path.getsize(file_path) // 1024
    
    page_count = 1
    word_count = 0
    key_sections = []
    text_content = ""
    
    if ext == ".pdf":
        from unstructured.partition.pdf import partition_pdf
        elements = partition_pdf(filename=file_path)
        pages = set()
        for el in elements:
            if hasattr(el, 'metadata') and hasattr(el.metadata, 'page_number'):
                if el.metadata.page_number:
                    pages.add(el.metadata.page_number)
            text_content += str(el) + " "
            if type(el).__name__ == "Title":
                key_sections.append(str(el)[:100])
        page_count = len(pages) if pages else 1
        word_count = len(text_content.split())
    elif ext in [".doc", ".docx"]:
        import tempfile
        from unstructured.partition.docx import partition_docx
        from spire.doc import Document as SpireDocument, FileFormat
        
        target_path = file_path
        temp_docx_path = None
        if ext == ".doc":
            document = SpireDocument()
            document.LoadFromFile(file_path)
            temp_fd, temp_docx_path = tempfile.mkstemp(suffix='.docx')
            os.close(temp_fd)
            document.SaveToFile(temp_docx_path, FileFormat.Docx)
            document.Close()
            target_path = temp_docx_path

        try:
            elements = partition_docx(filename=target_path)
            pages = set()
            for el in elements:
                # unstructured docx doesn't reliably have page_number but let's check
                if hasattr(el, 'metadata') and hasattr(el.metadata, 'page_number') and el.metadata.page_number:
                    pages.add(el.metadata.page_number)
                text = str(el)
                if "Evaluation Only. Created with Aspose.Words." in text or "Evaluation Warning: The document was created with Spire.Doc for Python." in text:
                    continue
                text_content += text + " "
                if type(el).__name__ == "Title":
                    key_sections.append(str(el)[:100])
            page_count = len(pages) if pages else 1
            word_count = len(text_content.split())
        finally:
            if temp_docx_path and os.path.exists(temp_docx_path):
                os.remove(temp_docx_path)
    elif ext == ".txt":
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            text_content = f.read()
        word_count = len(text_content.split())
    else:
        # Fallback
        word_count = 0
        
    # Limit key sections
    key_sections = key_sections[:10]
        
    structural = DocumentStructuralMetadata(
        page_count=page_count,
        word_count=word_count,
        file_size_kb=file_size_kb
    )
    
    # Generate description from actual content
    snippet = text_content[:300].strip().replace('\n', ' ') if text_content else "No text content extracted."
    description = f"Document '{filename}' ({word_count} words). Preview: {snippet}..."
    if key_sections:
        description += f" Key sections identified: {', '.join(key_sections[:5])}."
        
    semantic = DocumentSemanticMetadata(
        description=description,
        key_sections=key_sections
    )
    
    return DocumentDatasetMetadata(
        dataset_id=dataset_id,
        filename=filename,
        file_path=file_path,
        data_type="unstructured_document",
        structural_metadata=structural,
        semantic_metadata=semantic
    )

def extract_dataset_metadata(file_path: str, dataset_id: str, filename: str) -> Optional[DatasetMetadata]:
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext in [".csv", ".xls", ".xlsx"]:
        try:
            return extract_tabular_metadata(file_path, dataset_id, filename)
        except Exception as e:
            # Fallback or log
            print(f"Error extracting tabular metadata: {e}")
            return None
    else:
        try:
            return extract_document_metadata(file_path, dataset_id, filename)
        except Exception as e:
            print(f"Error extracting document metadata: {e}")
            return None
