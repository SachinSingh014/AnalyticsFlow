"""
AnalyticsFlow - Demo Data Seed Script
======================================
Populates all storage layers of the AnalyticsFlow system with realistic mock data.

Requirements (install before running):
    pip install pymongo redis pandas faker openpyxl fpdf2

Usage:
    python scripts/seed_demo_data.py

Configuration:
    Ensure MongoDB and Redis are running locally on their default ports, or
    set the environment variables MONGO_URI and REDIS_HOST / REDIS_PORT.
"""

import os
import json
import random
import datetime
import hashlib

import pandas as pd
import redis as redis_lib
from faker import Faker
from fpdf import FPDF
from pymongo import MongoClient

# ─────────────────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────────────────
MONGO_URI   = os.getenv("MONGO_URI",   "mongodb://localhost:27017")
MONGO_DB    = "analytics_flow_db"
REDIS_HOST  = os.getenv("REDIS_HOST",  "localhost")
REDIS_PORT  = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB    = 0

MOCK_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "mock")

fake = Faker()
Faker.seed(42)
random.seed(42)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────
def now_iso() -> str:
    return datetime.datetime.utcnow().isoformat() + "Z"


def banner(msg: str) -> None:
    print(f"\n{'=' * 60}")
    print(f"  {msg}")
    print(f"{'=' * 60}")


# ─────────────────────────────────────────────────────────────────────────────
# 1. Physical Mock Datasets
# ─────────────────────────────────────────────────────────────────────────────
def generate_physical_files():
    banner("STEP 1: Generating Physical Mock Files")
    os.makedirs(MOCK_DATA_DIR, exist_ok=True)

    # ── Q3 Sales Data (Excel, 500 rows) ──────────────────────────────────────
    regions  = ["North", "South", "East", "West", "Central"]
    quarters = ["Q3"]

    sales_data = {
        "transaction_id": [f"TXN-{str(i).zfill(5)}" for i in range(1, 501)],
        "region":         [random.choice(regions)    for _ in range(500)],
        "revenue":        [round(random.uniform(500, 50000), 2) for _ in range(500)],
        "sales_rep":      [fake.name()               for _ in range(500)],
        "quarter":        [random.choice(quarters)   for _ in range(500)],
    }
    sales_path = os.path.join(MOCK_DATA_DIR, "q3_sales_data.xlsx")
    pd.DataFrame(sales_data).to_excel(sales_path, index=False)
    print(f"  [OK] Created: {sales_path}")

    # ── AI Hackathon Metrics (CSV, 200 rows) ─────────────────────────────────
    frameworks  = ["PyTorch", "TensorFlow", "JAX", "scikit-learn", "Keras"]
    model_types = ["CNN", "Transformer", "LSTM", "GAN", "Random Forest", "SLM"]

    hackathon_data = {
        "team_id":        [f"TEAM-{str(i).zfill(4)}" for i in range(1, 201)],
        "model_type":     [random.choice(model_types) for _ in range(200)],
        "accuracy_score": [round(random.uniform(0.60, 0.99), 4) for _ in range(200)],
        "latency_ms":     [round(random.uniform(10, 500), 1)    for _ in range(200)],
        "framework":      [random.choice(frameworks)  for _ in range(200)],
    }
    csv_path = os.path.join(MOCK_DATA_DIR, "ai_hackathon_metrics.csv")
    pd.DataFrame(hackathon_data).to_csv(csv_path, index=False)
    print(f"  [OK] Created: {csv_path}")

    # ── System Design Doc (PDF, placeholder) ─────────────────────────────────
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "AnalyticsFlow - System Design Document", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Overview", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(0, 6, (
        "AnalyticsFlow is a multi-agent AI data analysis system. It uses LangGraph "
        "for orchestration, a Supervisor Agent as the central planner, and specialized "
        "sub-agents (Code Executor, Semantic Retriever, Report Agent) for execution. "
        "Data contracts are enforced via Pydantic schemas. All inter-agent communication "
        "uses strict JSON envelopes."
    ))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "2. Storage Architecture", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(0, 6, (
        "Redis is the high-speed RAM layer used for the sliding-window recent memory "
        "(Layer 1) and the LangGraph whiteboard checkpointer. MongoDB is the persistent "
        "disk layer used for rolling session summaries (Layer 2), global user memory "
        "(Layer 3), and OpenTelemetry-style telemetry logs."
    ))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "3. Agent List", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=10)
    agents = [
        "1. Interaction Agent   - Gateway and classifier",
        "2. Supervisor Agent    - Central orchestrator with Whiteboard access",
        "3. Memory Manager      - Manages Global Memory updates",
        "4. Data Strategist     - Dataset selection and query planning",
        "5. Code Executor       - DuckDB / Pandas / Python analytics",
        "6. Semantic Retriever  - RAG over PDFs and Word documents",
        "7. Validation Agent    - Result sanity checking",
        "8. Report Agent        - DOCX report generation",
        "9. Response Formatter  - User-facing answer generation",
    ]
    for agent in agents:
        pdf.cell(0, 6, agent, new_x="LMARGIN", new_y="NEXT")

    pdf_path = os.path.join(MOCK_DATA_DIR, "system_design_doc.pdf")
    pdf.output(pdf_path)
    print(f"  [OK] Created: {pdf_path}")


# ─────────────────────────────────────────────────────────────────────────────
# 2, 3 & 4. MongoDB Population
# ─────────────────────────────────────────────────────────────────────────────
def populate_mongodb():
    banner("STEP 2-4: Populating MongoDB")
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)

    # Confirm connection
    client.server_info()
    db = client[MONGO_DB]
    print(f"  [OK] Connected to MongoDB -> database: '{MONGO_DB}'")

    # ── Layer 3: Global Memory ─────────────────────────────────────────────
    col_global = db["global_memory"]
    col_global.drop()
    print("  [OK] Dropped existing 'global_memory' collection")

    global_docs = [
        {
            "user_id":      "user_sachin_7749",
            "category":     "demographic",
            "memory_key":   "user_name",
            "memory_value": "Sachin Singh",
            "created_at":   now_iso(),
            "last_updated": now_iso(),
        },
        {
            "user_id":      "user_sachin_7749",
            "category":     "domain_knowledge",
            "memory_key":   "technical_stack",
            "memory_value": (
                "Specializes in AI/ML, PyTorch, TensorFlow, and custom SLMs. "
                "Experienced in building multi-agent systems with LangGraph."
            ),
            "created_at":   now_iso(),
            "last_updated": now_iso(),
        },
        {
            "user_id":      "user_sachin_7749",
            "category":     "formatting_preference",
            "memory_key":   "chart_style",
            "memory_value": "Prefers high-contrast bar charts. Dislikes pie charts.",
            "created_at":   now_iso(),
            "last_updated": now_iso(),
        },
    ]

    for doc in global_docs:
        col_global.update_one(
            {"user_id": doc["user_id"], "memory_key": doc["memory_key"]},
            {"$setOnInsert": doc},
            upsert=True
        )
    print(f"  [OK] Seeded {len(global_docs)} documents into 'global_memory'")

    # ── Layer 2: Session Summaries ─────────────────────────────────────────
    col_sessions = db["session_summaries"]
    col_sessions.drop()
    print("  [OK] Dropped existing 'session_summaries' collection")

    session_doc = {
        "session_id": "sess_historical_001",
        "user_id":    "user_sachin_7749",
        "status":     "closed",
        "current_summary": (
            "User requested an analysis of Q2 hackathon performance. "
            "The Code Executor grouped scores by framework, revealing PyTorch models "
            "had a 15% higher accuracy score on average compared to TensorFlow baselines. "
            "User preferred the bar chart output. Final report was exported to DOCX."
        ),
        "last_updated": now_iso(),
        "created_at":   (
            datetime.datetime.utcnow() - datetime.timedelta(days=2)
        ).isoformat() + "Z",
    }
    col_sessions.update_one(
        {"session_id": "sess_historical_001"},
        {"$setOnInsert": session_doc},
        upsert=True
    )
    print(f"  [OK] Seeded 1 document into 'session_summaries'")

    # ── Telemetry Logs ─────────────────────────────────────────────────────
    col_telemetry = db["telemetry_logs"]
    col_telemetry.drop()
    print("  [OK] Dropped existing 'telemetry_logs' collection")

    trace_id  = "req_seed_demo_trace"
    root_span = "span_root_seed001"
    span_ia   = "span_ia_seed002"
    span_ce   = "span_ce_seed003"
    span_val  = "span_val_seed004"

    telemetry_docs = [
        # Root span
        {
            "trace_id":       trace_id,
            "span_id":        root_span,
            "parent_span_id": None,
            "timestamp":      (datetime.datetime.utcnow() - datetime.timedelta(seconds=12)).isoformat() + "Z",
            "agent":          "System",
            "action_type":    "GRAPH_LIFECYCLE",
            "action_name":    "graph_invoke",
            "status":         "SUCCESS",
            "attributes": {
                "input_payload":  {"user_original_prompt": "Analyze Q3 sales by region"},
                "output_payload": {"final_response": "Q3 revenue by region calculated successfully."},
                "latency_ms":     11320.5,
            },
            "error": None,
        },
        # Interaction Agent span
        {
            "trace_id":       trace_id,
            "span_id":        span_ia,
            "parent_span_id": root_span,
            "timestamp":      (datetime.datetime.utcnow() - datetime.timedelta(seconds=10)).isoformat() + "Z",
            "agent":          "InteractionAgent",
            "action_type":    "AGENT_THINKING",
            "action_name":    "interaction_node",
            "status":         "SUCCESS",
            "attributes": {
                "input_payload": {
                    "user_original_prompt": "Analyze Q3 sales by region",
                    "action_type": None,
                },
                "output_payload": {
                    "action_type": "execute_analytical_goal",
                    "payload": {
                        "user_original_prompt": "Analyze Q3 sales by region",
                        "extracted_goal":       "Analyze Q3 sales revenue grouped by region",
                        "detected_constraints": ["quarter = Q3"],
                    },
                },
                "latency_ms": 2341.0,
            },
            "error": None,
        },
        # Code Executor span (tool call)
        {
            "trace_id":       trace_id,
            "span_id":        span_ce,
            "parent_span_id": root_span,
            "timestamp":      (datetime.datetime.utcnow() - datetime.timedelta(seconds=7)).isoformat() + "Z",
            "agent":          "CodeExecutor",
            "action_type":    "TOOL_CALL",
            "action_name":    "execute_sql",
            "status":         "SUCCESS",
            "attributes": {
                "input_payload": {
                    "tool_name": "execute_sql",
                    "parameters": {
                        "sql": "SELECT region, SUM(revenue) AS total_revenue FROM q3_sales GROUP BY region ORDER BY total_revenue DESC"
                    },
                },
                "output_payload": {
                    "status": "success",
                    "result": [
                        {"region": "North",   "total_revenue": 1234567.89},
                        {"region": "West",    "total_revenue": 1102345.50},
                        {"region": "South",   "total_revenue": 987654.32},
                        {"region": "East",    "total_revenue": 876543.21},
                        {"region": "Central", "total_revenue": 654321.00},
                    ],
                },
                "latency_ms": 432.8,
            },
            "error": None,
        },
        # Validation Agent span
        {
            "trace_id":       trace_id,
            "span_id":        span_val,
            "parent_span_id": root_span,
            "timestamp":      (datetime.datetime.utcnow() - datetime.timedelta(seconds=3)).isoformat() + "Z",
            "agent":          "ValidationAgent",
            "action_type":    "AGENT_THINKING",
            "action_name":    "validation_node",
            "status":         "SUCCESS",
            "attributes": {
                "input_payload": {
                    "facts_to_validate": ["North region had highest Q3 revenue at $1.23M"],
                    "source_dataset":    "q3_sales_data.xlsx",
                },
                "output_payload": {
                    "validation_status": "PASSED",
                    "confidence_score":  0.97,
                    "validated_facts":   ["North region had highest Q3 revenue at $1.23M"],
                },
                "latency_ms": 1870.2,
            },
            "error": None,
        },
    ]
    col_telemetry.insert_many(telemetry_docs)
    print(f"  [OK] Seeded {len(telemetry_docs)} documents into 'telemetry_logs'")

    client.close()


# ─────────────────────────────────────────────────────────────────────────────
# 5. Redis Population
# ─────────────────────────────────────────────────────────────────────────────
def populate_redis():
    banner("STEP 5: Populating Redis")
    r = redis_lib.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)

    # Confirm connection
    r.ping()
    print(f"  [OK] Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")

    session_id         = "sess_active_999"
    sliding_window_key = f"session:{session_id}:sliding_window"
    whiteboard_key     = f"checkpoint:{session_id}:whiteboard"

    # ── Clean up existing keys ─────────────────────────────────────────────
    r.delete(sliding_window_key, whiteboard_key)
    print(f"  [OK] Cleared existing Redis keys for session '{session_id}'")

    # ── Layer 1: Sliding Window (Redis List) ───────────────────────────────
    messages = [
        {
            "role":      "user",
            "content":   "Can you analyze my Q3 sales data?",
            "timestamp": (datetime.datetime.utcnow() - datetime.timedelta(minutes=5)).isoformat() + "Z",
        },
        {
            "role":      "assistant",
            "agent":     "InteractionAgent",
            "content":   "Understood! I've classified your request as an analytical goal: 'Analyze Q3 sales revenue by region'. Routing to the Supervisor now.",
            "timestamp": (datetime.datetime.utcnow() - datetime.timedelta(minutes=4, seconds=58)).isoformat() + "Z",
        },
        {
            "role":      "system",
            "agent":     "Supervisor",
            "content":   "Whiteboard initialized. Goal set to 'Analyze Q3 revenue'. Delegating to Code Executor.",
            "timestamp": (datetime.datetime.utcnow() - datetime.timedelta(minutes=4, seconds=55)).isoformat() + "Z",
        },
        {
            "role":      "assistant",
            "agent":     "CodeExecutor",
            "content":   "SQL query executed successfully. North region leads Q3 with $1.23M total revenue.",
            "timestamp": (datetime.datetime.utcnow() - datetime.timedelta(minutes=4, seconds=50)).isoformat() + "Z",
        },
    ]

    for msg in messages:
        r.rpush(sliding_window_key, json.dumps(msg))
    # Set a 24-hour TTL to mimic session expiry
    r.expire(sliding_window_key, 86400)
    print(f"  [OK] RPUSH {len(messages)} messages into '{sliding_window_key}' (TTL: 24h)")

    # ── Whiteboard Checkpointer (Redis Key-Value) ──────────────────────────
    whiteboard_state = {
        "current_goal":      "Analyze Q3 revenue by region",
        "active_datasets":   ["q3_sales_data.xlsx"],
        "applied_filters":   {"quarter": "Q3"},
        "established_facts": [
            "North region: $1,234,567.89 total Q3 revenue",
            "West region: $1,102,345.50 total Q3 revenue",
            "South region: $987,654.32 total Q3 revenue",
        ],
        "current_blockers": None,
        "status":           "analysis_in_progress",
        "checkpointed_at":  now_iso(),
    }

    r.set(whiteboard_key, json.dumps(whiteboard_state))
    r.expire(whiteboard_key, 86400)
    print(f"  [OK] SET whiteboard state at '{whiteboard_key}' (TTL: 24h)")
    print(f"       active_datasets  : {whiteboard_state['active_datasets']}")
    print(f"       current_goal     : {whiteboard_state['current_goal']}")
    print(f"       established_facts: {len(whiteboard_state['established_facts'])} facts")


# ─────────────────────────────────────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  AnalyticsFlow - Demo Data Seed Script")
    print("=" * 60)

    try:
        generate_physical_files()
    except Exception as e:
        print(f"  [ERROR] Physical file generation failed: {e}")
        raise

    try:
        populate_mongodb()
    except Exception as e:
        print(f"  [ERROR] MongoDB population failed: {e}")
        print("  --> Is MongoDB running? Try: mongod --dbpath /data/db")
        raise

    try:
        populate_redis()
    except Exception as e:
        print(f"  [ERROR] Redis population failed: {e}")
        print("  --> Is Redis running? Try: redis-server")
        raise

    banner("ALL DONE - Seed data populated successfully!")
    print("  Physical files -> data/mock/")
    print("  MongoDB        -> analytics_flow_db")
    print("  Redis          -> localhost:6379 (db 0)")
    print()
