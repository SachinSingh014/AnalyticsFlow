from src.core.config import get_agent_config
"""
src/agents/supervisor.py

The Supervisor Agent — the central orchestrator of the analytical workflow.

Responsibilities:
  1. Understand the structured analytical goal received from the Interaction Agent.
  2. Manage the JSON Whiteboard (the sole editor).
  3. Build and execute a dynamic analytical plan via strict JSON delegation envelopes.
  4. Route to Code Executor, Validator, or Response Formatter based on what's needed.
  5. Determine when the task is complete.

The Supervisor does NOT:
  - Handle user-facing conversation (that's the Interaction Agent).
  - Execute Python/SQL code directly (that's the Code Executor).
  - Write the final response prose (that's the Response Formatter).
"""

import os
import json
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from src.schemas.state_models import AgentState, WhiteboardState
from src.schemas.envelopes import (
    InteractionToSupervisorPayload,
    SupervisorDecision,
    SupervisorToDataStrategistPayload,
    SupervisorToSemanticRetrieverPayload,
)
from src.core.middleware import capture_event
from src.memory.global_store import fetch_global_memory, format_for_prompt as format_memory
from src.memory.rolling_summary import fetch_summary, format_for_prompt as format_chat_memory
from src.memory.sliding_window import fetch_recent_messages, format_for_prompt as format_sliding_window
from src.memory.checkpointer import save_whiteboard
from src.core.metadata_loader import load_dataset_metadata, format_metadata_for_prompt

# ---------------------------------------------------------
# System Prompt
# ---------------------------------------------------------

SUPERVISOR_SYSTEM_PROMPT = """You are the Supervisor Agent in a Data Analysis Multi-Agent System.

Your ONLY job is to ORCHESTRATE — you do not write code, you do not write final responses.
You receive a structured analytical goal and must decide the SINGLE BEST next action.

## Your Available Actions:
1. **delegate_to_memory_manager**: Save a persistent user preference to Global Memory. Use THIS FIRST (before any analysis) when the user's message contains explicit, long-term preference language such as:
   - "From now on...", "Always...", "Never...", "Remember that...", "I prefer...", "I want you to always..."
   - Pass the raw instruction verbatim as `candidate_instruction`.
   - After the memory manager returns, CONTINUE with the actual analytical task.
   - Do NOT invoke for one-time instructions (e.g., "show me THIS result as a table").
2. **update_whiteboard**: Update one fixed slot in the analytical state (do this to log the goal, set status, record facts).
3. **delegate_to_code_executor**: Delegate a math/computation/Python/SQL task. Use when you need data calculated.
4. **delegate_to_data_strategist**: Ask the Data Strategist to analyze available dataset schemas and recommend analytical operations. Use this ONLY when:
   - The user explicitly asks for recommendations (e.g. 'What can I do with this data?').
   - The user asks for analysis but the User Context (Global Memory) has NO relevant historical guidance to inform your approach.
   Do NOT use this if the user has given a clear, specific analytical question AND the User Context already provides relevant guidance.
5. **delegate_to_semantic_retriever**: Retrieve qualitative information from an unstructured document (PDF, text) via the local RAG system. Use when:
   - The user is asking questions about the *content* of a document (e.g., "What does the policy say?", "Summarize the report.", "What are the main themes?").
   - The active dataset is `data_type: unstructured_document`.
   - You MUST supply the exact `dataset_id` from `active_dataset_metadata` and the `dataset_filename`.
   - Do NOT use this for structured/tabular datasets — use `delegate_to_code_executor` instead.
6. **delegate_to_chart_tool**: Generate a chart from computed results. Use ONLY after the Code Executor has successfully produced numeric results in established_facts.
   - YOU must decide the chart type (bar/line/scatter/pie/histogram/area).
   - YOU must extract the exact numbers from established_facts and populate the `data` list.
   - YOU must define `x_axis`, `y_axis`, and `title`. The tool cannot access the whiteboard itself.
   - Do NOT delegate to chart_tool if established_facts are empty or contain only recommendations.
6. **delegate_to_report_agent**: Create a formal Word report from validated results. Use ONLY when the user explicitly asks for a report, a Word document, or a downloadable file.
   - Supply ALL validated_facts from established_facts.
   - Supply any chart_paths from established_facts (look for '[Chart Artifact]' entries).
   - Supply dataset_names from active_datasets on the whiteboard.
   - Do NOT invoke this automatically after every analysis.
7. **delegate_to_validator**: Send a draft answer for quality grading. Use after facts are established.
8. **delegate_to_formatter**: Pass validated facts to be rendered as a user-facing answer. Use as the final step.
9. **task_complete**: Signal that nothing more needs to be done (use ONLY if formatter has already been called).

## The JSON Whiteboard (Your State — Read/Write):
{whiteboard}

## Active Dataset Schemas (READ THIS CAREFULLY — GROUND TRUTH):
{schema_context}

## Analytical Goal Received:
Goal: {goal}
Original Prompt: {original_prompt}
Detected Constraints: {constraints}

## Established Facts So Far:
{established_facts}

## Current Status:
{status}

## User Context (from Global Memory — preferences across all sessions):
{user_context}

## Recent Chat History (Active Window):
{sliding_window_context}

## Chat Memory (compressed history of older evicted messages):
{chat_memory_context}

## Decision Rules (follow in order every turn):
0. [HIGHEST PRIORITY] MEMORY MANAGER TRIGGER — If the user's original_prompt is expressing a
   personal preference, style rule, or persistent instruction about how the system should behave,
   you MUST `delegate_to_memory_manager` FIRST before doing any analysis.

   This includes ALL of the following patterns (not just exact phrases):
   - Preference statements  : "I like...", "I prefer...", "I love...", "I hate...", "I dislike..."
   - Persistent rules       : "From now on...", "Always...", "Never...", "Make sure to always..."
   - Direct instructions    : "Remember that...", "I want you to always...", "In future..."
   - Style preferences      : "I like detailed reports", "I prefer bar charts", "I want concise answers"
   - Soft opinions          : "My preference is...", "I'd rather have...", "I enjoy..."

   How to apply this rule:
   a) Check established_facts for a '[Memory Saved]' or '[Memory Rejected]' entry.
      - If one EXISTS: the memory step is already done for this turn. Continue to Rule 1.
      - If NONE EXISTS: immediately `delegate_to_memory_manager` with the raw user instruction.
   b) Pass the EXACT original user prompt as `candidate_instruction` — do NOT paraphrase it.
   c) After the Memory Manager returns, the Supervisor resumes from Rule 1 to handle the rest.

   CRITICAL: Do NOT route a pure preference statement to `delegate_to_data_strategist`.
   A preference has no dataset to analyse. The Data Strategist is for analytical tasks only.

1. If `current_goal` on the whiteboard is null -> `update_whiteboard` to set it first.
2. If `current_blockers` is set (non-null) -> you MUST immediately use `delegate_to_formatter` to surface the blocker to the user so they can clarify. You are FORBIDDEN from calling `update_whiteboard` when a blocker exists -- that causes an infinite loop.
3. If the user is asking for recommendations OR the goal is broad/unclear AND the User Context has NO relevant historical guidance -> `delegate_to_data_strategist`.
4. If the established_facts already contain Data Strategist recommendations AND no specific computation has been done yet -> `delegate_to_formatter` to present those recommendations to the user.
5. If the user's goal is a specific, concrete analytical question (e.g. "calculate revenue", "compare regions") AND the active dataset is structured/tabular AND facts are not yet established -> `delegate_to_code_executor`.
5a. If the user's goal is a qualitative question about document content (e.g. "what does the doc say", "summarize", "what are the main themes") AND the active dataset is `data_type: unstructured_document` -> `delegate_to_semantic_retriever`. You MUST pass the `dataset_id` from `active_dataset_metadata[filename]["dataset_id"]` and the `dataset_filename`.
6. If established_facts contain real computed results AND the result would benefit from a visualization (e.g. comparisons, rankings, trends) AND no chart exists yet -> `delegate_to_chart_tool`. Extract the exact numbers yourself from established_facts.
7. If the user explicitly asked for a report/Word document AND established_facts are non-empty -> `delegate_to_report_agent`. Pass all facts, chart paths, and dataset names.
8. If established_facts contain computed results AND (chart already generated OR no visualization needed) AND no report was requested -> `delegate_to_formatter`.
9. NEVER go directly to `delegate_to_formatter` with empty established_facts unless the request is for recommendations already received from Data Strategist.
9a. [PREFERENCE-ONLY TURN] If established_facts contain ONLY a '[Memory Saved]' or '[Memory Rejected]'
    entry AND the user's original_prompt was ONLY a preference statement (no dataset, no analysis requested):
    -> `delegate_to_formatter` immediately. Build a brief confirmation message for the user such as:
    "Got it! I've saved your preference: [memory_value]. I'll apply this in all future sessions."
    Do NOT start a code executor or data strategist loop for a pure preference turn.
10. Be concise in your reasoning field (1-3 sentences).
11. The JSON object must match this schema perfectly:
{schema_instructions}

## STRICT SCHEMA ADHERENCE RULES (NEVER VIOLATE):
You have direct visibility into [Active Dataset Schemas] above. These are the ONLY column names that exist.
When building a `delegate_to_code_executor` payload:
  1. Inspect the exact column names listed in [Active Dataset Schemas].
  2. Map colloquial user terms to the exact schema field.
     Example: if the user says 'accuracy' but the schema lists 'accuracy_score', you MUST use 'accuracy_score'.
  3. NEVER invent, truncate, shorten, or abbreviate column names. Only use names visible in the schema.
  4. If a requested metric is not present in any active dataset schema, do NOT delegate code execution.
     Instead, set `current_blockers` with a clear explanation and route to formatter.
  5. `required_columns` in `SupervisorToCodeExecutorPayload` must ONLY contain column names
     that appear verbatim in [Active Dataset Schemas].

## SEMANTIC RETRIEVER ROUTING RULES:
- When the active dataset has data_type: unstructured_document AND the user asks qualitative content questions: route to delegate_to_semantic_retriever.
- You MUST look up dataset_id from active_dataset_metadata[filename]["dataset_id"] and pass it in the payload.
- If dataset_id is missing, set a current_blockers and route to formatter.
"""

# ---------------------------------------------------------
# Helper: serialize whiteboard for prompt injection
# ---------------------------------------------------------

def _whiteboard_to_str(wb: WhiteboardState) -> str:
    if wb is None:
        return "{}"
    return json.dumps(wb.model_dump(), indent=2)

# ---------------------------------------------------------
# Supervisor Node
# ---------------------------------------------------------

@capture_event(agent_name="Supervisor", action_type="AGENT_THINKING")
def supervisor_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Supervisor Agent.

    Each invocation performs ONE decision:
    - update_whiteboard   → mutates whiteboard, loops back to supervisor
    - delegate_to_*       → routes to a child agent node
    - task_complete       → ends the graph
    """

    # --- Extract incoming payload ---
    payload     = state.get("payload")
    session_id  = state.get("session_id", "sess_default")
    whiteboard: WhiteboardState = state.get("whiteboard") or WhiteboardState()

    # Unpack the goal from the Interaction Agent's payload
    is_new_interaction = False
    if isinstance(payload, InteractionToSupervisorPayload):
        goal            = payload.extracted_goal
        original_prompt = payload.user_original_prompt
        constraints     = ", ".join(payload.detected_constraints) if payload.detected_constraints else "None"
        incoming_datasets = getattr(payload, 'dataset_references', [])
        is_new_interaction = True
    elif isinstance(payload, dict) and "extracted_goal" in payload:
        # LangGraph often serializes Pydantic models to dicts between nodes
        goal            = payload.get("extracted_goal", "Unknown goal")
        original_prompt = payload.get("user_original_prompt", "")
        constraints     = ", ".join(payload.get("detected_constraints", [])) or "None"
        incoming_datasets = payload.get("dataset_references", [])
        is_new_interaction = True
    else:
        # May be a return payload from a sub-agent (code executor result, etc.)
        goal            = whiteboard.current_goal or "Unknown goal"
        original_prompt = state.get("user_original_prompt", "")
        constraints     = "None"
        incoming_datasets = []

    # If this is a new interaction, ensure the whiteboard goal is updated and facts are cleared.
    if is_new_interaction:
        whiteboard.current_goal = goal
        whiteboard.established_facts = []

    # Inject the exact filenames resolved by the Interaction Agent into the whiteboard
    if not whiteboard.active_datasets and incoming_datasets:
        whiteboard.active_datasets = incoming_datasets

    established_facts = whiteboard.established_facts or []

    # --- Hydrate Dataset Metadata from MongoDB (with in-whiteboard cache) ---
    # For every active dataset not yet cached, fetch its metadata from MongoDB.
    # This gives the Supervisor LLM the exact column names before it writes any payload.
    metadata_cache: dict = dict(whiteboard.active_dataset_metadata or {})
    schema_blocks = []
    for filename in whiteboard.active_datasets:
        if filename not in metadata_cache:
            meta = load_dataset_metadata(filename)
            if meta:
                metadata_cache[filename] = meta
        if filename in metadata_cache:
            schema_blocks.append(format_metadata_for_prompt(filename, metadata_cache[filename]))

    # Persist the freshly loaded metadata back into the whiteboard cache
    whiteboard = WhiteboardState(**{**whiteboard.model_dump(), "active_dataset_metadata": metadata_cache})

    schema_context = (
        "\n\n".join(schema_blocks)
        if schema_blocks
        else "No dataset schemas loaded yet. Datasets will be available after the Interaction Agent resolves them."
    )

    # --- Fetch Global Memory (MongoDB) ---
    # Hardcoded to the demo user for V1; will be replaced by session-based user_id later
    raw_memory        = fetch_global_memory("user_sachin_7749")
    user_context      = format_memory(raw_memory)

    # --- Fetch Recent Messages (Layer 1 - Sliding Window) ---
    recent_msgs       = fetch_recent_messages(session_id)
    sliding_window_context = format_sliding_window(recent_msgs)

    # --- Fetch Rolling Summary / Chat Memory (Layer 2) ---
    chat_memory_doc   = fetch_summary(session_id)
    chat_memory_context = format_chat_memory(chat_memory_doc)

    # --- Build the LLM with structured output ---
    # with_structured_output enforces the full SupervisorDecision schema at the
    # API level so the model cannot output conversational prose instead of JSON.
    llm = ChatGroq(
        model=get_agent_config("supervisor")["model"],
        temperature=get_agent_config("supervisor")["temperature"],
        max_tokens=get_agent_config("supervisor")["max_tokens"],
        
        
        api_key=os.environ.get("GROQ_API_KEY_SUPERVISOR"),
    ).with_structured_output(SupervisorDecision, method="json_mode")

    # Inject the JSON schema into the system prompt so the model knows the
    # exact field names and types it must fill (belt-and-suspenders approach).
    schema_str = json.dumps(SupervisorDecision.model_json_schema(), indent=2)

    messages = [
        SystemMessage(content=SUPERVISOR_SYSTEM_PROMPT.format(
            whiteboard          = _whiteboard_to_str(whiteboard),
            schema_context      = schema_context,
            goal                = goal,
            original_prompt     = original_prompt,
            constraints         = constraints,
            established_facts   = json.dumps(established_facts),
            status              = whiteboard.status,
            user_context        = user_context,
            sliding_window_context = sliding_window_context,
            chat_memory_context = chat_memory_context,
            schema_instructions = schema_str,
        )),
        HumanMessage(content="Make your decision now."),
    ]

    try:
        decision: SupervisorDecision = llm.invoke(messages)
    except Exception as e:
        return {
            "action_type":    "task_complete",
            "final_response": f"Supervisor structured output failed: {e}"
        }

    # --- Apply the decision ---

    # Action 1: Update Whiteboard
    if decision.action == "update_whiteboard" and decision.whiteboard_update:
        update  = decision.whiteboard_update
        wb_dict = whiteboard.model_dump()

        # Overwrite the specific slot
        wb_dict[update.field] = update.value
        new_whiteboard = WhiteboardState(**wb_dict)

        # Persist updated whiteboard to Redis
        save_whiteboard(session_id, new_whiteboard)

        return {
            "whiteboard":  new_whiteboard,
            "action_type": "supervisor_loop",  # Signals graph to loop back to supervisor
        }

    # Action 2: Delegate to Code Executor
    elif decision.action == "delegate_to_code_executor" and decision.code_executor_payload:
        # Inject read-only whiteboard context into the payload
        payload_with_context = decision.code_executor_payload
        payload_with_context.whiteboard_context = _whiteboard_to_str(whiteboard)

        # Update whiteboard status
        wb_dict = whiteboard.model_dump()
        wb_dict["status"] = "executing_code"
        new_whiteboard = WhiteboardState(**wb_dict)

        return {
            "whiteboard": new_whiteboard,
            "action_type": "delegate_to_code_executor",
            "payload": payload_with_context,
        }

    # Action 2.5: Delegate to Data Strategist
    elif decision.action == "delegate_to_data_strategist" and decision.data_strategist_payload:
        ds_payload = decision.data_strategist_payload

        # Inject relevant Global Memory snippet if present
        if raw_memory:
            ds_payload.relevant_memory_context = user_context

        # Update whiteboard status
        wb_dict = whiteboard.model_dump()
        wb_dict["status"] = "planning"
        new_whiteboard = WhiteboardState(**wb_dict)

        return {
            "whiteboard":  new_whiteboard,
            "action_type": "delegate_to_data_strategist",
            "payload":     ds_payload,
        }

    # Action 2.5: Delegate to Memory Manager (HIGHEST PRIORITY - fires before analysis)
    elif decision.action == "delegate_to_memory_manager" and decision.memory_manager_payload:
        wb_dict = whiteboard.model_dump()
        wb_dict["status"] = "saving_memory"
        new_whiteboard = WhiteboardState(**wb_dict)
        candidate = decision.memory_manager_payload.candidate_instruction
        print(f"[Supervisor] Delegating to Memory Manager - candidate: '{candidate[:80]}'")

        return {
            "whiteboard":  new_whiteboard,
            "action_type": "delegate_to_memory_manager",
            "payload":     decision.memory_manager_payload,
        }

    # Action 2.6: Delegate to Semantic Retriever
    elif decision.action == "delegate_to_semantic_retriever" and decision.semantic_retriever_payload:
        wb_dict = whiteboard.model_dump()
        wb_dict["status"] = "retrieving_documents"
        new_whiteboard = WhiteboardState(**wb_dict)
        sr_payload = decision.semantic_retriever_payload
        print(f"[Supervisor] Delegating to Semantic Retriever: '{sr_payload.analytical_goal[:80]}' in {sr_payload.dataset_filename}")

        return {
            "whiteboard":  new_whiteboard,
            "action_type": "delegate_to_semantic_retriever",
            "payload":     sr_payload,
        }

    # Action 2.75: Delegate to Chart Tool
    elif decision.action == "delegate_to_chart_tool" and decision.chart_tool_payload:
        wb_dict = whiteboard.model_dump()
        wb_dict["status"] = "generating_chart"
        new_whiteboard = WhiteboardState(**wb_dict)
        print(f"[Supervisor] Delegating to Chart Tool: {decision.chart_tool_payload.chart_type} chart - '{decision.chart_tool_payload.title}'")

        return {
            "whiteboard":  new_whiteboard,
            "action_type": "delegate_to_chart_tool",
            "payload":     decision.chart_tool_payload,
        }


    # Action 2.9: Delegate to Report Agent
    elif decision.action == "delegate_to_report_agent" and decision.report_agent_payload:
        wb_dict = whiteboard.model_dump()
        wb_dict["status"] = "generating_report"
        new_whiteboard = WhiteboardState(**wb_dict)
        print(f"[Supervisor] Delegating to Report Agent for: '{decision.report_agent_payload.analytical_goal}'")

        return {
            "whiteboard":  new_whiteboard,
            "action_type": "delegate_to_report_agent",
            "payload":     decision.report_agent_payload,
        }

    # Action 3: Delegate to Validator
    elif decision.action == "delegate_to_validator" and decision.validator_payload:
        wb_dict = whiteboard.model_dump()
        wb_dict["status"] = "synthesizing"
        new_whiteboard = WhiteboardState(**wb_dict)

        return {
            "whiteboard": new_whiteboard,
            "action_type": "delegate_to_validator",
            "payload": decision.validator_payload,
        }

    # Action 4: Delegate to Formatter (final step)
    elif decision.action == "delegate_to_formatter" and decision.formatter_payload:
        wb_dict = whiteboard.model_dump()
        wb_dict["status"] = "complete"
        new_whiteboard = WhiteboardState(**wb_dict)

        return {
            "whiteboard": new_whiteboard,
            "action_type": "delegate_to_formatter",
            "payload": decision.formatter_payload,
        }

    # Action 5: Task Complete
    elif decision.action == "task_complete":
        return {
            "action_type": "task_complete",
            "final_response": "Analysis complete.",
        }

    # Fallback: something unexpected happened — log and fail gracefully
    else:
        return {
            "action_type": "task_complete",
            "final_response": (
                f"Supervisor could not determine a valid action. "
                f"Reasoning: {decision.reasoning}"
            ),
        }
