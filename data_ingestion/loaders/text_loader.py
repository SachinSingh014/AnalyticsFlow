import os
from typing import List
from llama_index.core.schema import Document
from data_ingestion.loaders.base import BaseLoader

class TextLoader(BaseLoader):
    def load(self) -> List[Document]:
        with open(self.file_path, "r", encoding="utf-8") as f:
            text = f.read()
        filename = os.path.basename(self.file_path)
        return [Document(text=text, metadata={"file_name": filename})]
