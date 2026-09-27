import os
import random
import pandas as pd
from datetime import datetime, timedelta
from faker import Faker
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

fake = Faker()
# Set seeds for reproducibility
Faker.seed(42)
random.seed(42)

FIXTURES_DIR = os.path.dirname(os.path.abspath(__file__))

def get_file_path(filename):
    return os.path.join(FIXTURES_DIR, filename)

# Constants
COMPANY = "Example Corporation"
INDUSTRY = "Technology Services"
REGIONS = ["North", "South", "East", "West", "Central"]
PRODUCTS = {
    "CloudSync Pro": {"category": "Software", "price": 1200, "cost": 300},
    "DataShield AI": {"category": "Software", "price": 2500, "cost": 500},
    "Network Hub X": {"category": "Hardware", "price": 850, "cost": 400},
    "Consulting Plus": {"category": "Services", "price": 5000, "cost": 2000},
}
CUSTOMER_SEGMENTS = ["Enterprise", "Mid-Market", "SMB", "Public Sector"]

def generate_pdf():
    pdf_path = get_file_path("analytics_test_large.pdf")
    doc = SimpleDocTemplate(pdf_path, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = styles['Heading1']
    h2_style = styles['Heading2']
    h3_style = styles['Heading3']
    body_style = styles['Normal']
    
    story = []
    
    sections = [
        ("Company Overview", f"{COMPANY} is a leading provider in the {INDUSTRY} sector. Since our founding, we have aimed to provide cutting-edge solutions to our clients. 2024 and 2025 marked significant transformation phases for the company. We expanded into new markets, restructured our product lines, and invested heavily in our workforce. In 2024, our revenue was steady at $12.5M, but with aggressive expansion in 2025, we achieved an astonishing total revenue of $18.2M. Example Corporation remains dedicated to our long-term vision of empowering businesses worldwide."),
        ("Revenue Performance", f"The revenue performance across 2024 and 2025 highlights a strong growth trajectory. In 2024, the total company revenue stood at $12.5M. This grew substantially in 2025 to reach $18.2M. The growth was primarily driven by our Enterprise segment and the successful launch of DataShield AI. While 2024 saw moderate growth rates of around 15%, 2025 broke historical records with a 45.6% year-over-year revenue increase. The financial health of Example Corporation has never been stronger."),
        ("Regional Performance", "Our regional operations showed diverse results. The North region maintained steady sales, but the real star of 2025 was the South region, generating $14.2M in aggregate regional revenues (inclusive of subsidiary contributions). The East region faced supply chain challenges, slightly missing their targets. The West region successfully onboarded 40 new enterprise clients. Central operations are being restructured for better efficiency in 2026. The South region's revenue increase in 2025 was primarily due to high adoption of CloudSync Pro among mid-market clients."),
        ("Sales Team Performance", "Example Corporation's sales team expanded significantly. Outstanding performances were noted in the Q3 and Q4 of 2025. Key sales representatives exceeded their individual quotas by over 120%. The average deal size increased from $4,500 in 2024 to $7,200 in 2025. This was aided by an intensive internal training program on upselling consulting services. Sales team morale is at an all-time high."),
        ("Product Performance", "Our product portfolio consists of CloudSync Pro, DataShield AI, Network Hub X, and Consulting Plus. DataShield AI was our highest-grossing product in 2025, bringing in over 40% of the software revenue. CloudSync Pro remains our steady workhorse, adopted by over 2000 SMBs. Network Hub X saw a 10% decline in hardware margins due to manufacturing costs, leading us to pivot towards software and services."),
        ("Customer Segments", "Enterprise customers remain our largest revenue source, accounting for 60% of our income. Mid-Market is our fastest-growing segment, showing a 55% growth in 2025. Public Sector contracts have longer sales cycles but provide excellent stability. SMBs primarily purchase CloudSync Pro on subscription models. Example Corporation is focusing marketing efforts on Mid-Market tech companies for the upcoming year."),
        ("Employee Growth", "Our workforce is the backbone of Example Corporation. Employee count started at 120 in early 2024. Due to the regional expansion, particularly in the South and West, our employee count grew to 160 by the end of 2025. We hired 15 new engineers for the DataShield AI project and expanded our sales team by 20 heads. Employee retention rate remains excellent at 94%."),
        ("Operating Expenses", "Operating expenses rose in 2025 to support our rapid growth. Marketing spend increased by 30% to capture the Mid-Market sector. R&D expenses were heavily skewed towards Q1 and Q2 2024 for developing DataShield AI. Total operating expenses in 2024 were $8.5M, rising to $11.1M in 2025. Despite higher expenses, our profit margins improved due to economies of scale."),
        ("Quarterly Performance", "Q1 2024 started slow with $2.5M in revenue. Growth accelerated in Q3 2024 ($3.5M). 2025 saw massive jumps: Q1 2025 reached $4.1M, and Q4 2025 finished exceptionally strong at $5.8M. The fourth quarter is historically our strongest due to Enterprise budget flush and annual contract renewals."),
        ("Business Targets", "For 2026, our revenue target is set aggressively at $25M. We aim to increase our employee count to 200. The units target for DataShield AI is 5,000 licenses. We are also aiming to reduce operating expense ratios from 60% of revenue to 55% through automation and efficiency gains."),
        ("Management Commentary", "The executive team is highly optimistic. The CEO noted, '2025 was a watershed year for Example Corporation. We proved that our product strategy resonates deeply with enterprise needs.' The CFO emphasized the need for disciplined spending in 2026 to ensure the rapid growth translates into sustained profitability."),
        ("Risks and Challenges", "The primary challenge identified for 2025 was supply chain constraints affecting Network Hub X hardware margins. For 2026, the main risks include increased competition in the AI data security space and potential macroeconomic slowdowns affecting SMB IT budgets. We are mitigating this by focusing on long-term enterprise contracts."),
        ("Strategic Initiatives", "Key initiatives include expanding into the European market, launching a partner channel program, and acquiring a small analytics startup to bolster our consulting practice. We are also investing $2M in a new internal CRM to improve sales efficiency."),
        ("Outlook", "The outlook for Example Corporation is exceptionally bright. We are well-positioned in a growing market. The shift towards software and services provides higher margins and recurring revenue. We expect consistent 30% YoY growth over the next three years."),
        ("KPI Definitions", "Revenue: Total recognized sales. Margin: Revenue minus COGS. Operating Expenses: SG&A plus R&D. Active Customers: Clients with billing in the last 12 months. Retention: Percentage of previous year's revenue renewed.")
    ]
    
    # Generate long content by expanding the sections significantly
    for title, base_text in sections:
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 12))
        
        # Add the base text
        story.append(Paragraph(base_text, body_style))
        story.append(Spacer(1, 12))
        
        # Add lots of filler text related to the topic to make it long
        for i in range(15):
            filler = f"Furthermore, concerning {title.lower()}, our strategic reviews indicate consistent trends matching the broader {INDUSTRY} patterns. "
            filler += fake.paragraph(nb_sentences=5) + " "
            filler += f"The impact on our 2024 and 2025 metrics for {COMPANY} was carefully monitored by our regional directors. "
            filler += fake.paragraph(nb_sentences=4)
            story.append(Paragraph(filler, body_style))
            story.append(Spacer(1, 12))
            
        story.append(PageBreak())
        
    doc.build(story)

def generate_txt():
    txt_path = get_file_path("analytics_test_large.txt")
    
    sections = [
        ("COMPANY OVERVIEW", f"{COMPANY} is a leading provider in the {INDUSTRY} sector. Since our founding, we have aimed to provide cutting-edge solutions to our clients. 2024 and 2025 marked significant transformation phases for the company. In 2024, our revenue was steady at $12.5M, but with aggressive expansion in 2025, we achieved an astonishing total revenue of $18.2M."),
        ("REVENUE", f"The revenue performance across 2024 and 2025 highlights a strong growth trajectory. In 2024, the total company revenue stood at $12.5M. This grew substantially in 2025 to reach $18.2M. While 2024 saw moderate growth rates of around 15%, 2025 broke historical records with a 45.6% year-over-year revenue increase."),
        ("REGIONAL PERFORMANCE", "Our regional operations showed diverse results. The North region maintained steady sales, but the real star of 2025 was the South region, generating $14.2M in aggregate regional revenues. The East region faced supply chain challenges. Central operations are being restructured for better efficiency in 2026. The South region's revenue increase in 2025 was primarily due to high adoption of CloudSync Pro among mid-market clients."),
        ("SALES TEAM", "Example Corporation's sales team expanded significantly. Key sales representatives exceeded their individual quotas by over 120%. The average deal size increased from $4,500 in 2024 to $7,200 in 2025."),
        ("PRODUCTS", "Our product portfolio consists of CloudSync Pro, DataShield AI, Network Hub X, and Consulting Plus. DataShield AI was our highest-grossing product in 2025, bringing in over 40% of the software revenue. Network Hub X saw a 10% decline in hardware margins due to manufacturing costs."),
        ("CUSTOMERS", "Enterprise customers remain our largest revenue source, accounting for 60% of our income. Mid-Market is our fastest-growing segment, showing a 55% growth in 2025. Example Corporation is focusing marketing efforts on Mid-Market tech companies for the upcoming year."),
        ("EMPLOYEES", "Employee count started at 120 in early 2024. Due to the regional expansion, particularly in the South and West, our employee count grew to 160 by the end of 2025. Employee retention rate remains excellent at 94%."),
        ("EXPENSES", "Operating expenses rose in 2025 to support our rapid growth. Total operating expenses in 2024 were $8.5M, rising to $11.1M in 2025. Despite higher expenses, our profit margins improved due to economies of scale."),
        ("TARGETS", "For 2026, our revenue target is set aggressively at $25M. We aim to increase our employee count to 200. The units target for DataShield AI is 5,000 licenses."),
        ("RISKS", "The primary challenge identified for 2025 was supply chain constraints affecting Network Hub X hardware margins. For 2026, the main risks include increased competition in the AI data security space and potential macroeconomic slowdowns."),
        ("OUTLOOK", "The outlook for Example Corporation is exceptionally bright. We are well-positioned in a growing market. We expect consistent 30% YoY growth over the next three years.")
    ]
    
    with open(txt_path, 'w', encoding='utf-8') as f:
        for title, base_text in sections:
            f.write(f"=== {title} ===\n\n")
            f.write(base_text + "\n\n")
            
            for i in range(15):
                filler = f"Regarding {title}, our internal reviews confirm expectations for {COMPANY}. "
                filler += fake.paragraph(nb_sentences=6) + " "
                filler += f"The {INDUSTRY} trends strongly correlate with our observed data for 2024 and 2025. "
                filler += fake.paragraph(nb_sentences=5)
                f.write(filler + "\n\n")

def generate_tabular_data():
    # Employees (100 rows)
    emp_data = []
    for i in range(1, 105):
        emp_data.append({
            "employee_id": f"EMP{i:03d}",
            "employee_name": fake.name(),
            "department": random.choice(["Sales", "Engineering", "Marketing", "HR", "Finance"]),
            "region": random.choice(REGIONS),
            "joining_date": fake.date_between(start_date='-5y', end_date='today').isoformat(),
            "salary": random.randint(50000, 150000),
            "performance_score": round(random.uniform(2.5, 5.0), 1)
        })
    df_employees = pd.DataFrame(emp_data)
    sales_reps = df_employees[df_employees['department'] == 'Sales']['employee_name'].tolist()
    if not sales_reps:
        sales_reps = [fake.name() for _ in range(10)]

    # Products
    prod_data = []
    for i, (pname, pinfo) in enumerate(PRODUCTS.items(), 1):
        prod_data.append({
            "product_id": f"PRD{i:03d}",
            "product_name": pname,
            "category": pinfo['category'],
            "unit_price": pinfo['price'],
            "cost": pinfo['cost'],
            "target_units": random.randint(1000, 5000)
        })
    df_products = pd.DataFrame(prod_data)

    # Customers (300 rows)
    cust_data = []
    for i in range(1, 305):
        cust_data.append({
            "customer_id": f"CUST{i:04d}",
            "customer_segment": random.choice(CUSTOMER_SEGMENTS),
            "region": random.choice(REGIONS),
            "industry": fake.company_suffix(),
            "annual_value": random.randint(10000, 500000),
            "status": random.choice(["Active", "Churned", "Onboarding"])
        })
    df_customers = pd.DataFrame(cust_data)

    # Sales (1000 rows for XLSX, 2000 rows for CSV)
    def generate_sales(n_rows):
        sales_data = []
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2025, 12, 31)
        days_diff = (end_date - start_date).days
        
        for i in range(1, n_rows + 1):
            s_date = start_date + timedelta(days=random.randint(0, days_diff))
            year = s_date.year
            quarter = f"Q{(s_date.month - 1) // 3 + 1}"
            product = random.choice(list(PRODUCTS.keys()))
            price = PRODUCTS[product]['price']
            units = random.randint(1, 50)
            revenue = units * price
            discount = round(random.uniform(0, 0.2) * revenue, 2)
            
            sales_data.append({
                "transaction_id": f"TXN{i:06d}",
                "date": s_date.strftime("%Y-%m-%d"),
                "quarter": f"{year}-{quarter}",
                "region": random.choice(REGIONS),
                "sales_rep": random.choice(sales_reps),
                "product": product,
                "customer_segment": random.choice(CUSTOMER_SEGMENTS),
                "units": units,
                "revenue": revenue - discount,
                "discount": discount
            })
        return pd.DataFrame(sales_data)

    df_sales_xlsx = generate_sales(1200)
    df_sales_csv = generate_sales(2500)

    # Targets
    targets_data = []
    for y in [2024, 2025, 2026]:
        for q in ["Q1", "Q2", "Q3", "Q4"]:
            for r in REGIONS:
                targets_data.append({
                    "year": y,
                    "quarter": q,
                    "region": r,
                    "revenue_target": random.randint(500000, 2000000),
                    "units_target": random.randint(100, 1000)
                })
    df_targets = pd.DataFrame(targets_data)

    # Quarterly Summary
    q_summary_data = []
    for y in [2024, 2025]:
        for q in ["Q1", "Q2", "Q3", "Q4"]:
            for r in REGIONS:
                rev = random.randint(400000, 2500000)
                opex = rev * random.uniform(0.4, 0.7)
                q_summary_data.append({
                    "year": y,
                    "quarter": q,
                    "region": r,
                    "revenue": rev,
                    "units": random.randint(200, 1500),
                    "operating_expense": round(opex, 2),
                    "profit": round(rev - opex, 2),
                    "margin": round((rev - opex) / rev, 2)
                })
    df_q_summary = pd.DataFrame(q_summary_data)

    # Write XLSX
    xlsx_path = get_file_path("analytics_test_large.xlsx")
    with pd.ExcelWriter(xlsx_path, engine='openpyxl') as writer:
        df_sales_xlsx.to_excel(writer, sheet_name='Sales', index=False)
        df_employees.to_excel(writer, sheet_name='Employees', index=False)
        df_products.to_excel(writer, sheet_name='Products', index=False)
        df_customers.to_excel(writer, sheet_name='Customers', index=False)
        df_targets.to_excel(writer, sheet_name='Targets', index=False)
        df_q_summary.to_excel(writer, sheet_name='Quarterly_Summary', index=False)

    # Write CSV
    csv_path = get_file_path("analytics_test_large.csv")
    df_sales_csv.to_csv(csv_path, index=False)

if __name__ == "__main__":
    print("Generating PDF...")
    generate_pdf()
    print("Generating TXT...")
    generate_txt()
    print("Generating Tabular Data (XLSX, CSV)...")
    generate_tabular_data()
    print("Done!")
