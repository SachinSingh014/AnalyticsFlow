import os
from typing import List
from llama_index.core.schema import Document
from data_ingestion.loaders.base import BaseLoader
from unstructured.partition.pdf import partition_pdf

class PDFLoader(BaseLoader):
    def load(self) -> List[Document]:
        elements = partition_pdf(filename=self.file_path)
        
        pages_content = {}
        for el in elements:
            page_num = el.metadata.page_number if hasattr(el, 'metadata') and hasattr(el.metadata, 'page_number') else 1
            if page_num not in pages_content:
                pages_content[page_num] = []
            pages_content[page_num].append(str(el))
            
        docs = []
        filename = os.path.basename(self.file_path)
        for page_num, content_list in pages_content.items():
            text = "\n".join(content_list)
            if text.strip():
                docs.append(Document(
                    text=text,
                    metadata={
                        "page_number": page_num,
                        "file_name": filename
                    }
                ))
            
        return docs
