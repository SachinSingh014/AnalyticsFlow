import os
import tempfile
import re
from typing import List
from llama_index.core.schema import Document
from data_ingestion.loaders.base import BaseLoader
from unstructured.partition.docx import partition_docx
from spire.doc import Document as SpireDocument
from spire.doc import FileFormat

class WordLoader(BaseLoader):
    def load(self) -> List[Document]:
        filename = os.path.basename(self.file_path)
        ext = os.path.splitext(self.file_path)[1].lower()
        
        target_path = self.file_path
        temp_docx_path = None
        
        if ext == '.doc':
            # Convert legacy .doc to .docx using Spire.Doc
            document = SpireDocument()
            document.LoadFromFile(self.file_path)
            
            temp_fd, temp_docx_path = tempfile.mkstemp(suffix='.docx')
            os.close(temp_fd)
            
            document.SaveToFile(temp_docx_path, FileFormat.Docx)
            document.Close()
            target_path = temp_docx_path

        try:
            elements = partition_docx(filename=target_path)
            
            # unstructured does not support page_number for docx in the same way as PDF, 
            # but it does parse paragraphs, headings, etc. We'll group by category or just make docs.
            # To preserve semantic chunking, let's group adjacent elements or use sections if available.
            # Actually, we can return the entire document or logical chunks.
            # The prompt says: "Word documents must go through the existing chunking implementation."
            # The existing chunker splits text by tokens/sentences. So we can just join elements,
            # or if they have distinct metadata, we can create multiple Documents.
            
            # Let's create Documents by section or simply one Document.
            # Wait, the prompt says "preserve useful structural metadata such as: heading, section, paragraph, table"
            # The elements have `.category`. We can yield each element as a document or group them.
            # Since the chunker handles large Documents, we can group elements by sections, or just append everything.
            
            docs = []
            
            current_section = "Unknown"
            # We can extract text and if we encounter a heading, update the current section.
            
            for el in elements:
                text = str(el).strip()
                if not text:
                    continue
                
                # Filter Spire.Doc Evaluation text
                if "Evaluation Only. Created with Aspose.Words." in text or "Evaluation Warning: The document was created with Spire.Doc for Python." in text:
                    continue
                text = re.sub(r'Evaluation Warning: The document was created with Spire.Doc for Python\.', '', text).strip()
                if not text:
                    continue
                
                metadata = {
                    "file_name": filename,
                    "element_type": type(el).__name__,
                }
                
                if type(el).__name__ == "Title":
                    current_section = text
                
                metadata["section"] = current_section
                
                if hasattr(el, 'metadata'):
                    if hasattr(el.metadata, 'page_number') and el.metadata.page_number:
                        metadata["page_number"] = el.metadata.page_number
                
                docs.append(Document(
                    text=text,
                    metadata=metadata
                ))
            
            return docs
            
        finally:
            if temp_docx_path and os.path.exists(temp_docx_path):
                os.remove(temp_docx_path)
