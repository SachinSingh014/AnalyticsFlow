# -*- coding: utf-8 -*-
"""
src/agents/memory_manager.py

Memory Manager Agent (Agent 4) - LangGraph Node

The SOLE WRITER of the Global Memory (Layer 3) database.

Responsibilities:
  - Receive memory candidates from the Supervisor
  - Use an LLM (with structured output) to evaluate, classify, and structure them
  - Enforce the strict 4-category schema from global_memory.md
  - Upsert accepted records to MongoDB via save_global_memory() (key-based overwrite)
  - Reject one-time instructions, conversational filler, or duplicates
  - Return result to Supervisor and continue the orchestration loop

This agent does NOT:
  - Perform any data analysis
  - Manage Chat Memory or Analytical State
  - Read or write any agent's whiteboard directly
  - Orchestrate other agents

Schema enforced (from global_memory.md):
    {
        "user_id":      str,
        "category":     "demographic" | "formatting_preference" |
                        "analytical_constraint" | "domain_knowledge"
        "memory_key":   str   # unique key — enables OVERWRITE of old rule
        "memory_value": str   # the stored rule/fact
        "last_updated": str   # ISO timestamp
    }

Architecture:
    SUPERVISOR
        |
    SupervisorToMemoryManagerPayload
    (candidate_instruction, source_context)
        |
        v
    Memory Manager LLM
    (Structured output: MemoryRecord with decision/category/key/value)
        |
      accept?
      /      \\
    YES       NO
     |         |
    save_global_memory()   (drop candidate)
    MongoDB upsert
     |
    MemoryManagerToSupervisorPayload -> Supervisor (loop continues)
"""

import os
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from src.schemas.state_models import AgentState, WhiteboardState
from src.schemas.envelopes import (
    SupervisorToMemoryManagerPayload,
    MemoryRecord,
    MemoryManagerToSupervisorPayload,
)
from src.memory.global_store import save_global_memory, fetch_global_memory, format_for_prompt
from src.core.middleware import capture_event


# ---------------------------------------------------------
# System Prompt
# ---------------------------------------------------------

MEMORY_MANAGER_SYSTEM_PROMPT = """You are the Memory Manager Agent in a Data Analysis Multi-Agent System.

Your ONLY job is to act as the strict gatekeeper of the user's Global Memory database.
You receive a "memory candidate" — an instruction or preference the user expressed.
You evaluate it, and decide whether it deserves to be permanently stored.

## STRICT EVALUATION RULES:

### Accept a candidate ONLY if ALL of the following are true:
1. It is a PERSISTENT, long-term user preference or constraint.
   Signals: "From now on...", "I always want...", "Never...", "Remember that...", "I prefer..."
2. It is about the USER (their identity, preferences, working style, domain).
3. It will be useful across MULTIPLE future conversations — not just this one.
4. It is not already captured in the existing memories shown below (check before creating a duplicate).

### Reject a candidate if ANY of the following is true:
- It is a one-time instruction ("show me this in a table" for the current result).
- It is an analytical request or question ("what is the revenue?").
- It is vague or contains no actionable preference.
- It is already captured in current global memories (avoid duplicate storage).

## CATEGORY RULES (you must pick exactly one):
- **demographic**: User identity info (name, role, company, timezone, language preference).
- **formatting_preference**: How output should be presented (chart types, tables, report style, verbosity, language tone).
- **analytical_constraint**: Rules governing HOW analysis is executed (preferred tools, forbidden methods, code style).
- **domain_knowledge**: Industry expertise, data context, technical stack, recurring domain-specific facts.

## MEMORY KEY RULES:
- Use a short, lowercase, underscore-separated key (e.g., `chart_style`, `user_name`, `code_execution_rules`).
- The key is the OVERWRITE handle. If a similar preference already exists under a key, REUSE that same key so the old rule is replaced.
- Never create multiple keys for the same concept.

## MEMORY VALUE RULES:
- Write as a factual, self-contained statement (not a command to the AI).
- CORRECT:   "User prefers high-contrast bar charts. Dislikes pie charts."
- INCORRECT: "Always use bar charts."
- Include enough context to be useful when read in isolation.

## OUTPUT:
Always produce a complete MemoryRecord with all fields correctly set.
If rejecting, set decision='reject' and provide a brief rejection_reason.
If accepting, set category, memory_key, and memory_value. Leave rejection_reason as null.
"""


# ---------------------------------------------------------
# Memory Manager Node
# ---------------------------------------------------------

@capture_event(agent_name="MemoryManager", action_type="AGENT_THINKING")
def memory_manager_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Memory Manager Agent.

    1. Unpacks the SupervisorToMemoryManagerPayload.
    2. Fetches current Global Memory to provide context (prevent duplicates).
    3. Calls LLM with MemoryRecord structured output to evaluate the candidate.
    4. If accepted: calls save_global_memory() to upsert in MongoDB.
    5. Appends result log to established_facts.
    6. Returns to Supervisor via supervisor_loop.
    """
    payload    = state.get("payload")
    whiteboard: WhiteboardState = state.get("whiteboard") or WhiteboardState()
    wb_dict    = whiteboard.model_dump()
    session_id = state.get("session_id", "default_session")

    # Derive user_id from session_id (simple prefix-based mapping for V1)
    user_id = session_id.split("_")[0] if session_id else "default_user"

    # ── Unpack payload ────────────────────────────────────────────────────────
    if isinstance(payload, SupervisorToMemoryManagerPayload):
        candidate   = payload.candidate_instruction
        source_ctx  = payload.source_context or "Not specified"
    elif isinstance(payload, dict) and "candidate_instruction" in payload:
        candidate   = payload["candidate_instruction"]
        source_ctx  = payload.get("source_context", "Not specified")
    else:
        error_fact = "[MemoryManager] Error: invalid or missing payload."
        facts = list(wb_dict.get("established_facts") or [])
        facts.append(error_fact)
        wb_dict["established_facts"] = facts
        return {
            "whiteboard":  WhiteboardState(**wb_dict),
            "action_type": "supervisor_loop",
            "payload": MemoryManagerToSupervisorPayload(
                status="error",
                error="Invalid memory manager payload.",
            ),
        }

    print(f"[MemoryManager] Evaluating candidate: '{candidate[:100]}'")

    # ── Fetch current Global Memory (to help LLM avoid duplicates) ────────────
    current_memory = fetch_global_memory(user_id)
    current_memory_text = format_for_prompt(current_memory) if current_memory else "No existing memories."

    # ── Build human message ───────────────────────────────────────────────────
    human_message = f"""## Memory Candidate to Evaluate:
{candidate}

## Source Context (what was happening when this was said):
{source_ctx}

## Current Global Memory (check for duplicates before deciding):
{current_memory_text}

Now evaluate this candidate. Produce a complete MemoryRecord.
If you accept it, assign the correct category, a meaningful memory_key,
and a factual memory_value. If you reject it, explain why."""

    # ── Call LLM with structured output ──────────────────────────────────────
    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0.1,   # Very low — classification must be precise
        api_key=os.environ.get("GROQ_API_KEY_FORMATTER"),
    )
    structured_llm = llm.with_structured_output(MemoryRecord)

    try:
        record: MemoryRecord = structured_llm.invoke([
            SystemMessage(content=MEMORY_MANAGER_SYSTEM_PROMPT),
            HumanMessage(content=human_message),
        ])

    except Exception as e:
        error_msg  = f"Memory Manager LLM call failed: {e}"
        facts      = list(wb_dict.get("established_facts") or [])
        facts.append(f"[MemoryManager Error] {error_msg}")
        wb_dict["established_facts"] = facts
        return {
            "whiteboard":  WhiteboardState(**wb_dict),
            "action_type": "supervisor_loop",
            "payload": MemoryManagerToSupervisorPayload(
                status="error",
                error=error_msg,
            ),
        }

    # ── Act on LLM decision ───────────────────────────────────────────────────
    facts = list(wb_dict.get("established_facts") or [])

    if record.decision == "accept" and record.category and record.memory_key and record.memory_value:
        # Upsert to MongoDB
        result = save_global_memory(
            user_id      = user_id,
            category     = record.category,
            memory_key   = record.memory_key,
            memory_value = record.memory_value,
        )

        db_action = result.get("status", "unknown")    # "upserted" | "updated" | "error"
        action_taken = "created" if db_action == "upserted" else ("updated" if db_action == "updated" else "error")

        if db_action != "error":
            fact = (
                f"[Memory Saved] category={record.category} | "
                f"key={record.memory_key} | action={action_taken}"
            )
            print(f"[MemoryManager] Accepted and saved: {record.memory_key} ({record.category})")
        else:
            fact = f"[MemoryManager Error] Failed to save to DB: {result.get('error')}"
            action_taken = "error"

        facts.append(fact)
        wb_dict["established_facts"] = facts

        return_payload = MemoryManagerToSupervisorPayload(
            status       = "accepted",
            action_taken = action_taken,
            category     = record.category,
            memory_key   = record.memory_key,
        )

    else:
        # Rejected — log reason but continue Supervisor loop
        reason = record.rejection_reason or "Candidate deemed non-persistent or already captured."
        fact   = f"[Memory Rejected] {reason}"
        print(f"[MemoryManager] Rejected: {reason}")
        facts.append(fact)
        wb_dict["established_facts"] = facts

        return_payload = MemoryManagerToSupervisorPayload(
            status           = "rejected",
            action_taken     = "rejected",
            rejection_reason = reason,
        )

    # ── Return to Supervisor ──────────────────────────────────────────────────
    return {
        "whiteboard":  WhiteboardState(**wb_dict),
        "action_type": "supervisor_loop",
        "payload":     return_payload,
    }
