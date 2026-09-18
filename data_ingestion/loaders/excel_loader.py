import os
import pandas as pd
from typing import List
from llama_index.core.schema import Document
from data_ingestion.loaders.base import BaseLoader

class ExcelLoader(BaseLoader):
    def load(self) -> List[Document]:
        excel_file = pd.ExcelFile(self.file_path)
        docs = []
        filename = os.path.basename(self.file_path)
        
        for sheet_name in excel_file.sheet_names:
            df = pd.read_excel(self.file_path, sheet_name=sheet_name)
            for index, row in df.iterrows():
                row_items = []
                for col in df.columns:
                    val = row[col]
                    if pd.notna(val):
                        row_items.append(f"{col}: {val}")
                
                if row_items:
                    # Index + 2 accounts for 0-indexed pandas and the header row
                    row_num = index + 2
                    text_representation = f"Sheet: {sheet_name} | Row: {row_num} | " + " | ".join(row_items)
                    docs.append(Document(
                        text=text_representation,
                        metadata={
                            "sheet_name": sheet_name,
                            "row_start": row_num,
                            "row_end": row_num,
                            "file_name": filename
                        }
                    ))
        return docs
