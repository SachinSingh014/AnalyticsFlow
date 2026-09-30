import os
import pandas as pd
from typing import List
from llama_index.core.schema import Document
from data_ingestion.loaders.base import BaseLoader

class CSVLoader(BaseLoader):
    def load(self) -> List[Document]:
        docs = []
        filename = os.path.basename(self.file_path)
        
        df = pd.read_csv(self.file_path)
        for index, row in df.iterrows():
            row_items = []
            for col in df.columns:
                val = row[col]
                if pd.notna(val):
                    row_items.append(f"{col}: {val}")
            
            if row_items:
                row_num = index + 2
                text_representation = f"Row: {row_num} | " + " | ".join(row_items)
                docs.append(Document(
                    text=text_representation,
                    metadata={
                        "row_start": row_num,
                        "row_end": row_num,
                        "file_name": filename
                    }
                ))
        return docs
