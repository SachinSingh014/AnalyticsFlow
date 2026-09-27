from src.core.config import load_config
"""
src/agents/data_strategist.py

The Data Strategist Agent — the system's analytical planning advisor.

Responsibilities:
  1. Examine available dataset schemas and metadata.
  2. Optionally perform a web search (DuckDuckGo) to find industry-standard
     KPIs or analytical techniques for specialized domains.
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

Internal Architecture (Two-Step Chain):
  Step 1 — Research Phase (tool-enabled, no JSON mode):
    The LLM is given the dataset schemas + user goal. If the domain is
    specialized, it may call DuckDuckGoSearchRun to look up industry KPIs
    before formulating its analysis plan.
  Step 2 — Formatting Phase (strict JSON mode, no tools):
    The entire conversation history (including search results) is fed to a
    second LLM instance locked to JSON output. It must produce a valid
    DataStrategistToSupervisorPayload or crash gracefully.
"""

import json
import os
import logging
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from src.tools.retrieval.web_search import duckduckgo_search, get_web_search_tools
from src.schemas.state_models import AgentState, WhiteboardState
from src.schemas.envelopes import (
    SupervisorToDataStrategistPayload,
    DataStrategistToSupervisorPayload,
    RecommendedOperation,
    DatasetAssessment,
)
from src.core.middleware import capture_event

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Web Search Tools (imported from central src/tools/retrieval/web_search.py)
# ─────────────────────────────────────────────────────────────────────────────

_search_tool = duckduckgo_search
_tools = get_web_search_tools()

# ─────────────────────────────────────────────────────────────────────────────
# Known Dataset Schemas (V1 Mock Metadata Extractor)
# In a future version, this will be replaced by a real metadata scanner
# that reads the SQLite metadata database dynamically.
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


def _get_dataset_metadata(dataset_references: list[str], id_to_filename: dict) -> dict:
    """
    Look up the schema for each requested dataset.
    Returns a dict of {filename: schema} for known files.
    For unknown files, returns a placeholder entry.
    """
    metadata = {}
    for ref in dataset_references:
        # Resolve dataset_id to filename if needed
        resolved_ref = id_to_filename.get(ref, ref)
        # Normalize: match by basename regardless of path
        basename = os.path.basename(resolved_ref)
        if basename in _KNOWN_DATASET_SCHEMAS:
            metadata[basename] = _KNOWN_DATASET_SCHEMAS[basename]
        else:
            metadata[basename] = {
                "type": "unknown",
                "summary": f"No schema metadata available for '{basename}' (ID: {ref}). Cannot make specific recommendations."
            }
    # If no references provided, return nothing rather than everything (enforce isolation)
    return metadata


# ─────────────────────────────────────────────────────────────────────────────
# System Prompts
# ─────────────────────────────────────────────────────────────────────────────

# Step 1 — Research Phase (tool-enabled, free text output)
RESEARCH_SYSTEM_PROMPT = """You are the Data Strategist Agent in a multi-agent data analysis system.

Your job is to PLAN analytical recommendations — you do not execute code, write SQL, or generate responses.

## Your Task:
Given the user's goal and the available dataset metadata, identify meaningful analytical operations that COULD be performed.

## User's Goal:
{user_goal}

## Available Dataset Schemas:
{dataset_metadata}

## Relevant Historical Context (from User Memory):
{memory_context}

## Tool Usage Rules:
- You have access to a web search tool (DuckDuckGo).
- If the user's goal or the dataset domain is highly specialized (e.g. financial KPIs, ML model benchmarking, healthcare analytics, supply chain), USE the web search tool to find industry-standard analytical operations, KPIs, or data science techniques BEFORE formulating your recommendations.
- Search for things like: "standard KPIs for [domain]", "best analytical techniques for [data type]", "industry metrics for [goal]".
- If the domain is general and well-understood (e.g. basic revenue totals, simple counts), you do NOT need to search.
- After searching (or deciding not to), write a concise analytical plan summarizing the best operations to recommend.

## Analysis Rules:
- Only recommend analyses the dataset columns can actually support.
- Do NOT recommend sentiment analysis on numerical data.
- Each recommendation must have a clear reason tied to the specific columns available.
- Assign priority: high (directly addresses user goal), medium (complementary), low (exploratory).
- If the goal is broad, recommend the 3-5 most valuable operations.
- If the dataset is a document (unstructured), recommend semantic retrieval operations, not SQL queries.

Write your analysis plan as clear, structured text. Do NOT output JSON here."""

# Step 2 — Formatting Phase instruction appended to the research conversation
# Explicitly includes the schema so the model knows the exact field names.
FORMAT_INSTRUCTION_TEMPLATE = """Based on your research and analysis above, now produce your final structured output.
You MUST return a valid JSON object. No markdown, no explanation — ONLY raw JSON.

The JSON object MUST use these EXACT field names:
{schema_instructions}

Example of the structure:
{{"dataset_assessment": {{"type": "structured_tabular", "summary": "..."}}, "recommended_operations": [{{"operation": "...", "reason": "...", "priority": "high", "required_data": ["col1"]}}], "status": "success", "reason": null}}"""


# ─────────────────────────────────────────────────────────────────────────────
# Data Strategist Node
# ─────────────────────────────────────────────────────────────────────────────

@capture_event(agent_name="DataStrategist", action_type="AGENT_THINKING")
def data_strategist_node(state: AgentState) -> AgentState:
    if not load_config()["agents"].get("data_strategist", True):
        from src.schemas.envelopes import DataStrategistToSupervisorPayload, DatasetAssessment
        return {**state, "action_type": "supervisor_loop", "payload": DataStrategistToSupervisorPayload(dataset_assessment=DatasetAssessment(type="unknown", summary="Disabled"), recommended_operations=[], status="insufficient_information", reason="Data Strategist disabled in settings")}

    """
    LangGraph node for the Data Strategist Agent.

    Two-step internal chain:
      Step 1 (Research): Tool-enabled LLM performs optional web search,
                         then writes a free-text analytical plan.
      Step 2 (Format):   Strict JSON LLM converts that plan into a
                         DataStrategistToSupervisorPayload.
    """
    payload = state.get("payload")
    whiteboard = state.get("whiteboard")

    # ── Resolve the input ────────────────────────────────────────────────────
    if isinstance(payload, SupervisorToDataStrategistPayload):
        user_goal      = payload.user_goal
        dataset_refs   = payload.dataset_references or []
        memory_context = payload.relevant_memory_context or "No historical context provided."
    else:
        # Fallback: use what is available from the whiteboard
        user_goal      = (whiteboard.current_goal if whiteboard else None) or "Recommend analyses for available datasets."
        dataset_refs   = (whiteboard.active_datasets if whiteboard else None) or []
        memory_context = "No historical context provided."

    # ── Load metadata for the requested datasets ─────────────────────────────
    id_to_filename = whiteboard.dataset_id_to_filename if whiteboard else {}
    dataset_metadata = _get_dataset_metadata(dataset_refs, id_to_filename)
    metadata_str     = json.dumps(dataset_metadata, indent=2)

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 1 — Research Phase (tool-enabled, no JSON mode)
    # ─────────────────────────────────────────────────────────────────────────
    research_llm = ChatGroq(
        model=load_config()["llm"]["model_name"],
        temperature=load_config()["llm"]["temperature"],
        max_tokens=load_config()["llm"]["max_tokens"],
        
        api_key=os.environ.get("GROQ_API_KEY_DATA_STRATEGIST"),
    ).bind_tools(_tools)

    # Build initial message history
    system_msg = SystemMessage(content=RESEARCH_SYSTEM_PROMPT.format(
        user_goal=user_goal,
        dataset_metadata=metadata_str,
        memory_context=memory_context,
    ))
    human_msg = HumanMessage(content="Research the dataset domain and write your analytical plan.")
    messages = [system_msg, human_msg]

    # Agentic loop: let the LLM call tools until it produces a final text response
    MAX_TOOL_ROUNDS = 3
    for round_num in range(MAX_TOOL_ROUNDS):
        ai_response = research_llm.invoke(messages)
        messages.append(ai_response)

        # Check if the LLM requested any tool calls
        if not hasattr(ai_response, "tool_calls") or not ai_response.tool_calls:
            # No tool calls — the LLM is done researching
            logger.info(f"DataStrategist: Research complete after {round_num} tool round(s).")
            break

        # Execute each requested tool call
        for tool_call in ai_response.tool_calls:
            tool_name = tool_call.get("name", "")
            tool_args = tool_call.get("args", {})
            tool_id   = tool_call.get("id", f"call_{round_num}")

            if tool_name == "duckduckgo_search":
                query = tool_args.get("query", user_goal)
                logger.info(f"DataStrategist: Searching web for: '{query}'")
                try:
                    search_result = _search_tool.run(query)
                except Exception as e:
                    search_result = f"Search failed: {e}"

                messages.append(ToolMessage(
                    content=search_result,
                    tool_call_id=tool_id,
                ))
            else:
                # Unknown tool — return an error message so the LLM can recover
                messages.append(ToolMessage(
                    content=f"Unknown tool '{tool_name}'. Only 'duckduckgo_search' is available.",
                    tool_call_id=tool_id,
                ))
    else:
        # Safety: if we exhausted all rounds, the last message is already appended
        logger.warning("DataStrategist: Reached max tool rounds. Proceeding with current context.")

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 2 — Formatting Phase (raw LLM + manual JSON parsing)
    # Using raw ChatGroq + json.loads() instead of with_structured_output to
    # avoid Groq open-source model hallucinating field names.
    # ─────────────────────────────────────────────────────────────────────────
    schema_str     = json.dumps(DataStrategistToSupervisorPayload.model_json_schema(), indent=2)
    format_instruction = FORMAT_INSTRUCTION_TEMPLATE.format(schema_instructions=schema_str)

    format_llm = ChatGroq(
        model=load_config()["llm"]["model_name"],
        temperature=load_config()["llm"]["temperature"],
        max_tokens=load_config()["llm"]["max_tokens"],
        
        api_key=os.environ.get("GROQ_API_KEY_DATA_STRATEGIST"),
    )

    format_messages = messages + [HumanMessage(content=format_instruction)]

    strategy: DataStrategistToSupervisorPayload
    try:
        raw_response = format_llm.invoke(format_messages)
        raw_text = raw_response.content.strip()
        # Strip markdown fences if the model wraps output in ```json ... ```
        if raw_text.startswith("```"):
            raw_text = raw_text.split("```")[1]
            if raw_text.startswith("json"):
                raw_text = raw_text[4:]
        parsed   = json.loads(raw_text)
        strategy = DataStrategistToSupervisorPayload(**parsed)
    except Exception as e:
        logger.error(f"DataStrategist: Structured output formatting failed: {e}")
        strategy = DataStrategistToSupervisorPayload(
            dataset_assessment=DatasetAssessment(type="unknown", summary="Failed to produce structured output."),
            recommended_operations=[],
            status="insufficient_information",
            reason=f"Structured output failed: {e}"
        )

    # ── Format recommendations as established facts for the whiteboard ───────
    fact_lines = []
    if strategy.status == "success" and strategy.recommended_operations:
        fact_lines.append(
            f"[Data Strategist] Dataset assessment: {strategy.dataset_assessment.summary}"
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
    wb_dict = whiteboard.model_dump() if whiteboard else {}
    wb_dict["established_facts"] = updated_facts
    wb_dict["status"]            = "planning"
    new_whiteboard = WhiteboardState(**wb_dict)

    return {
        "whiteboard":  new_whiteboard,
        "payload":     strategy,           # hand the structured strategy to Supervisor
        "action_type": "supervisor_loop",  # always return to Supervisor for final decision
    }
