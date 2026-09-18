import os
import pandas as pd
from fpdf import FPDF

FIXTURES_DIR = os.path.dirname(os.path.abspath(__file__))

def create_txt():
    content = """The main purpose of the system is to provide a complete, production-quality RAG ingestion layer that operates 100% on-device. 
It supports PDF, TXT, and Excel formats without relying on any cloud API."""
    with open(os.path.join(FIXTURES_DIR, "sample.txt"), "w", encoding="utf-8") as f:
        f.write(content)

def create_excel():
    df = pd.DataFrame({
        "Region": ["North", "South", "North", "East"],
        "Product": ["Product A", "Product B", "Product C", "Product A"],
        "Quarter": ["Q1", "Q1", "Q2", "Q3"],
        "Revenue": [2500000, 1800000, 3100000, 1500000],
        "Units": [100, 80, 120, 60]
    })
    
    file_path = os.path.join(FIXTURES_DIR, "sample.xlsx")
    with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name="Sales", index=False)

def create_pdf():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt="Example Corporation", ln=1, align='C')
    pdf.cell(200, 10, txt="", ln=1)
    pdf.cell(200, 10, txt="Revenue:", ln=1)
    pdf.cell(200, 10, txt="2024: $10M", ln=1)
    pdf.cell(200, 10, txt="2025: $14M", ln=1)
    pdf.cell(200, 10, txt="", ln=1)
    pdf.cell(200, 10, txt="Employees:", ln=1)
    pdf.cell(200, 10, txt="2024: 120", ln=1)
    pdf.cell(200, 10, txt="2025: 160", ln=1)
    
    file_path = os.path.join(FIXTURES_DIR, "sample.pdf")
    pdf.output(file_path)

if __name__ == "__main__":
    create_txt()
    create_excel()
    try:
        create_pdf()
        print("Generated PDF")
    except Exception as e:
        print(f"Failed to generate PDF: {e}")
    print("Fixtures created successfully.")
