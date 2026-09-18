"""
src/agents/data_strategist.py

The Data Strategist Agent — the system's analytical planning advisor.

Responsibilities:
  1. Examine available dataset schemas and metadata.
  2. Identify meaningful analytical operations that could be performed.
  3. Return a prioritized, structured recommendation list to the Supervisor.

The Data Strategist does NOT:
  - Execute any code or SQL.
  - Generate charts.
  - Write final responses.
  - Make orchestration decisions (that is the Supervisor's job).

It is called by the Supervisor in exactly TWO scenarios:
  a) The user explicitly asks for recommendations ("What can I do with this data?").
  b) The user asks for analysis but Global Memory has no relevant historical
     guidance to inform the Supervisor's analytical approach.
"""

import json
import re
import os
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from src.schemas.state_models import AgentState
from src.schemas.envelopes import (
    SupervisorToDataStrategistPayload,
    DataStrategistToSupervisorPayload,
    RecommendedOperation,
)
from src.core.middleware import capture_event

# ─────────────────────────────────────────────────────────────────────────────
# Known Dataset Schemas (V1 Mock Metadata Extractor)
# In a future version, this will be replaced by a real metadata scanner
# that reads the file headers/schema dynamically.
# ─────────────────────────────────────────────────────────────────────────────

_KNOWN_DATASET_SCHEMAS = {
    "q3_sales_data.xlsx": {
        "type": "structured_tabular",
        "format": "Excel (.xlsx)",
        "rows": 500,
        "columns": {
            "transaction_id": "string — unique identifier per sale",
            "region":         "categorical — one of [North, South, East, West, Central]",
            "revenue":        "float — sale amount in USD",
            "sales_rep":      "string — name of the sales representative",
            "quarter":        "categorical — always 'Q3' in this dataset",
        },
        "summary": "Q3 sales transactions dataset. Contains revenue figures segmented by region and sales representative."
    },
    "ai_hackathon_metrics.csv": {
        "type": "structured_tabular",
        "format": "CSV (.csv)",
        "rows": 200,
        "columns": {
            "team_id":        "string — unique team identifier",
            "model_type":     "categorical — one of [CNN, Transformer, LSTM, GAN, Random Forest, SLM]",
            "accuracy_score": "float — model accuracy between 0.60 and 0.99",
            "latency_ms":     "float — inference latency in milliseconds",
            "framework":      "categorical — one of [PyTorch, TensorFlow, JAX, scikit-learn, Keras]",
        },
        "summary": "AI Hackathon performance metrics. Contains model accuracy and latency scores for different frameworks and model types."
    },
    "system_design_doc.pdf": {
        "type": "unstructured_document",
        "format": "PDF (.pdf)",
        "pages": 1,
        "topics": ["System Overview", "Storage Architecture", "Agent List"],
        "summary": "AnalyticsFlow system design document. Contains text about the multi-agent architecture, storage layers, and agent responsibilities. Best suited for semantic retrieval and Q&A."
    },
}

def _get_dataset_metadata(dataset_references: list[str]) -> dict:
    """
    Look up the schema for each requested dataset.
    Returns a dict of {filename: schema} for known files.
    For unknown files, returns a placeholder entry.
    """
    metadata = {}
    for ref in dataset_references:
        # Normalize: match by basename regardless of path
        basename = os.path.basename(ref)
        if basename in _KNOWN_DATASET_SCHEMAS:
            metadata[basename] = _KNOWN_DATASET_SCHEMAS[basename]
        else:
            metadata[basename] = {
                "type": "unknown",
                "summary": f"No schema metadata available for '{basename}'. Cannot make specific recommendations."
            }
    # If no references provided, return all known datasets
    if not dataset_references:
        metadata = _KNOWN_DATASET_SCHEMAS
    return metadata

# ─────────────────────────────────────────────────────────────────────────────
# System Prompt
# ─────────────────────────────────────────────────────────────────────────────

DATA_STRATEGIST_SYSTEM_PROMPT = """You are the Data Strategist Agent in a multi-agent data analysis system.

Your ONLY job is to RECOMMEND — you do not execute code, write SQL, or generate responses.

## Your Task:
Given the user's goal and the available dataset metadata, identify meaningful analytical operations that COULD be performed. Your recommendations must be grounded in what the data actually supports.

## User's Goal:
{user_goal}

## Available Dataset Schemas:
{dataset_metadata}

## Relevant Historical Context (from User Memory):
{memory_context}

## Rules:
- Only recommend analyses the dataset columns can actually support.
- Do NOT recommend sentiment analysis on numerical data, or regression if there's no suitable target.
- Each recommendation must have a clear reason tied to the specific columns available.
- Assign priority based on how directly the analysis addresses the user's goal.
- If the goal is broad (e.g. "analyze this data"), recommend the 3-5 most valuable operations.
- If the dataset is a document (unstructured), recommend semantic retrieval operations, not SQL queries.
- If you cannot determine any meaningful operation, return status: "insufficient_information".

## Output Format:
Return a single valid JSON object. Use EXACTLY this structure:

{{
  "dataset_assessment": {{
    "type": "structured_tabular",
    "summary": "One sentence describing the dataset content."
  }},
  "recommended_operations": [
    {{
      "operation": "Short analysis name",
      "reason": "Why this is supported by the available columns.",
      "priority": "high",
      "required_data": ["column_a", "column_b"]
    }}
  ],
  "status": "success",
  "reason": null
}}

Rules:
- "priority" must be one of: "high", "medium", "low".
- "status" must be "success" or "insufficient_information".
- If status is "insufficient_information", set "reason" to a short explanation and "recommended_operations" to [].
- Do not include any text outside the JSON object.
"""


# ─────────────────────────────────────────────────────────────────────────────
# Data Strategist Node
# ─────────────────────────────────────────────────────────────────────────────

@capture_event(agent_name="DataStrategist", action_type="AGENT_THINKING")
def data_strategist_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Data Strategist Agent.

    Receives a SupervisorToDataStrategistPayload, analyzes dataset schemas,
    and returns a DataStrategistToSupervisorPayload with recommended operations.
    """
    payload: SupervisorToDataStrategistPayload = state.get("payload")
    whiteboard = state.get("whiteboard")

    # ── Resolve the input ─────────────────────────────────────────────────────
    if isinstance(payload, SupervisorToDataStrategistPayload):
        user_goal          = payload.user_goal
        dataset_refs       = payload.dataset_references or []
        memory_context     = payload.relevant_memory_context or "No historical context provided."
    else:
        # Fallback: use what is available from the whiteboard
        user_goal      = (whiteboard.current_goal if whiteboard else None) or "Recommend analyses for available datasets."
        dataset_refs   = (whiteboard.active_datasets if whiteboard else None) or []
        memory_context = "No historical context provided."

    # ── Load metadata for the requested datasets ───────────────────────────
    dataset_metadata = _get_dataset_metadata(dataset_refs)
    metadata_str     = json.dumps(dataset_metadata, indent=2)

    # ── Build LLM call ─────────────────────────────────────────────────────
    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0.0,
        model_kwargs={"response_format": {"type": "json_object"}}
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", DATA_STRATEGIST_SYSTEM_PROMPT),
        ("human", "Generate your analytical recommendations now.")
    ])

    chain = prompt | llm

    raw_response = chain.invoke({
        "user_goal":        user_goal,
        "dataset_metadata": metadata_str,
        "memory_context":   memory_context,
    })

    # ── Parse the response ─────────────────────────────────────────────────
    content = raw_response.content.strip()
    if content.startswith("```"):
        match = re.search(r"```(?:json)?(.*?)```", content, re.DOTALL)
        if match:
            content = match.group(1).strip()

    try:
        parsed   = json.loads(content)
        strategy = DataStrategistToSupervisorPayload.model_validate(parsed)
    except Exception as e:
        # Graceful fallback — return as insufficient info rather than crashing
        strategy = DataStrategistToSupervisorPayload(
            dataset_assessment={"type": "unknown", "summary": "Failed to parse strategist output."},
            recommended_operations=[],
            status="insufficient_information",
            reason=f"JSON parsing failed: {e}"
        )

    # ── Format recommendations as established facts for the whiteboard ─────
    # Convert the structured recommendations into human-readable strings
    # so the Supervisor can reason about them on its next loop.
    fact_lines = []
    if strategy.status == "success" and strategy.recommended_operations:
        fact_lines.append(
            f"[Data Strategist] Dataset assessment: {strategy.dataset_assessment.get('summary', '')}"
        )
        for i, op in enumerate(strategy.recommended_operations, 1):
            fact_lines.append(
                f"[Data Strategist] Recommendation {i} [{op.priority.upper()}]: "
                f"{op.operation} — {op.reason}"
            )
    else:
        fact_lines.append(
            f"[Data Strategist] Insufficient information: {strategy.reason or 'Cannot determine meaningful analyses.'}"
        )

    # Merge into existing whiteboard facts
    existing_facts = (whiteboard.established_facts if whiteboard else None) or []
    updated_facts  = existing_facts + fact_lines

    # Update whiteboard
    from src.schemas.state_models import WhiteboardState
    wb_dict = whiteboard.model_dump() if whiteboard else {}
    wb_dict["established_facts"] = updated_facts
    wb_dict["status"]            = "planning"
    new_whiteboard = WhiteboardState(**wb_dict)

    return {
        "whiteboard":  new_whiteboard,
        "payload":     strategy,           # hand the structured strategy to Supervisor
        "action_type": "supervisor_loop",  # always return to Supervisor for final decision
    }
