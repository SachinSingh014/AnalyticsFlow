import os
from docx import Document
from spire.doc import Document as SpireDocument, FileFormat

def create_word_datasets():
    fixtures_dir = os.path.dirname(os.path.abspath(__file__))
    docx_path = os.path.join(fixtures_dir, "analytics_test_large.docx")
    doc_path = os.path.join(fixtures_dir, "analytics_test_large.doc")

    doc = Document()
    doc.add_heading('Example Corporation Annual Review 2024-2025', 0)
    
    doc.add_heading('Company Overview', 1)
    doc.add_paragraph(
        'Company: Example Corporation\n'
        'Industry: Technology Services\n'
        'Period: 2024–2025\n'
        'Example Corporation is a leader in Technology Services, providing innovative solutions like DataShield AI and CloudSync Pro.'
    )
    
    doc.add_heading('Financial Performance', 1)
    doc.add_paragraph('The revenue growth from 2024 to 2025 was substantial across all our regions (North, South, East, West, Central).')
    doc.add_paragraph('Revenue: 2024: $10M 2025: $14M Employees: 2024: 120 2025: 160 Example Corporation')
    
    doc.add_heading('Key Metrics', 2)
    # Add a table
    table = doc.add_table(rows=1, cols=3)
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Year'
    hdr_cells[1].text = 'Revenue'
    hdr_cells[2].text = 'Employees'
    
    row_cells = table.add_row().cells
    row_cells[0].text = '2024'
    row_cells[1].text = '$10M'
    row_cells[2].text = '120'
    
    row_cells = table.add_row().cells
    row_cells[0].text = '2025'
    row_cells[1].text = '$14M'
    row_cells[2].text = '160'
    
    doc.add_heading('Management Commentary', 1)
    for _ in range(20):
        doc.add_paragraph(
            'The management believes that the strategic investments in DataShield AI will yield significant returns '
            'in the upcoming quarters. Our commitment to the Public Sector and Enterprise customers remains strong.'
        )

    doc.save(docx_path)
    print(f"Created {docx_path}")

    # Create .doc version using Spire.Doc
    s_doc = SpireDocument()
    s_doc.LoadFromFile(docx_path)
    s_doc.SaveToFile(doc_path, FileFormat.Doc)
    s_doc.Close()
    print(f"Created {doc_path}")

if __name__ == '__main__':
    create_word_datasets()
