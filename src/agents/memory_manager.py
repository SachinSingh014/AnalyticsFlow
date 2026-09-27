from src.core.config import load_config
# -*- coding: utf-8 -*-
"""
src/agents/memory_manager.py

Memory Manager Agent (Agent 4) - LangGraph Node

The SOLE WRITER of Global Memory. Acts as a gatekeeper that decides what
information is valuable enough to persist across chat sessions.

Architecture:
    SUPERVISOR
        |
    SupervisorToMemoryManagerPayload
    (candidate_instruction, source_context)
        |
        v
    Memory Manager LLM
    (Structured output: MemoryRecord)
        |
        +-- decision == "reject" --> log and return to Supervisor
        |
        +-- decision == "accept"
                |
                v
            save_global_memory()   <- MongoDB upsert (category + memory_key)
                |
                v
            MemoryManagerToSupervisorPayload -> Supervisor

Enforcement rules:
  - Valid categories: demographic, formatting_preference, analytical_constraint, domain_knowledge
  - memory_key is the natural primary key -> writing the same key OVERWRITES the old value
  - No other agent may write to global_memory directly
  - Conservative gatekeeper: when in doubt, REJECT (10 quality memories > 10,000 noise)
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
from src.memory.global_store import save_global_memory, fetch_global_memory, format_for_prompt, VALID_CATEGORIES
from src.core.middleware import capture_event


# ---------------------------------------------------------
# System Prompt
# ---------------------------------------------------------

MEMORY_MANAGER_SYSTEM_PROMPT = """You are the Memory Manager Agent in a Data Analysis Multi-Agent System.

You are the SOLE GATEKEEPER of Global Memory. You alone decide what gets
permanently remembered about the user. You are a CONSERVATIVE guardian — it
is far better to reject a bad candidate than to pollute memory with noise.

## Your Responsibility:
You receive a `candidate_instruction` — a raw user statement that MIGHT be
worth remembering across future sessions. You must:
  1. Evaluate whether it deserves to be permanently stored.
  2. If yes: classify it into the correct category, assign a `memory_key`, and write a clean `memory_value`.
  3. If no: reject it with a clear reason.

## Memory Schema (MUST follow exactly):
Every accepted memory must fit ONE of these four categories:

  - "demographic"           : User identity (name, role, organisation, location).
  - "formatting_preference" : How the user wants output displayed (chart style,
                              table vs bullet, language, report format).
  - "analytical_constraint" : Rules about HOW analysis must be performed
                              (e.g. "always use Pandas first", "never round numbers").
  - "domain_knowledge"      : User's technical domain, tools, industry, or expertise
                              (e.g. "Specialises in AI/ML and PyTorch").

## memory_key Rules (CRITICAL):
- Must be short snake_case (e.g. "chart_style", "user_name", "code_execution_rules").
- It is the NATURAL PRIMARY KEY. If you use the same key again, the old value is OVERWRITTEN.
- Choose the key carefully so that future updates of the SAME preference reuse it.
- Examples: chart_style, preferred_output_format, user_name, code_execution_rules,
  preferred_analysis_library, report_style, data_domain.

## memory_value Rules:
- Write a concise, canonical, future-tense instruction (not a transcript).
- Normalise the phrasing but preserve the user's exact intent.
- Good: "Always use high-contrast bar charts. Dislikes pie charts."
- Bad:  "The user said they like bar charts in the chat today."
- CRITICAL OVERWRITE RULE: Because writing to the same `memory_key` overwrites the old value, you MUST read the `{current_memory}` provided below. If you are updating an existing key (e.g., changing chart preference), but the old value also contains completely unrelated rules (e.g., report detail level), you MUST carry over those unrelated rules into your new `memory_value` so they are not lost!

## ACCEPT conditions (ALL must be true):
  1. The preference is PERSISTENT (will still apply in future sessions).
  2. It is specifically about the USER (not a one-time task instruction).
  3. It would meaningfully improve future interactions if remembered.
  4. There is clear, explicit intent (not vague or ambiguous).

## REJECT conditions (ANY is sufficient to reject):
  - One-time task instruction: "show me THIS result as a table" (not persistent).
  - Too vague: "make it better" (no actionable rule).
  - Not about the user: "what is the capital of France?" (factual query).
  - Already common sense / not personalisation: "give me correct answers".
  - Analytical fact, not a preference: "Revenue was $49,969" (belongs in whiteboard, not memory).

## Current Global Memory (for deduplication awareness):
{current_memory}

Be conservative. When in doubt, REJECT.
"""


# ---------------------------------------------------------
# Memory Manager Node
# ---------------------------------------------------------

@capture_event(agent_name="MemoryManager", action_type="AGENT_THINKING")
def memory_manager_node(state: AgentState) -> AgentState:
    if not load_config()["agents"].get("memory_manager", True):
        return {**state, "action_type": "supervisor_loop"}

    """
    LangGraph node for the Memory Manager Agent.

    1. Unpacks the SupervisorToMemoryManagerPayload.
    2. Fetches current Global Memory for deduplication context.
    3. Calls the LLM with structured output (MemoryRecord) to evaluate
       the candidate.
    4. If accepted: calls save_global_memory() to upsert into MongoDB.
    5. Appends a [Memory] log entry to established_facts.
    6. Returns MemoryManagerToSupervisorPayload to the Supervisor.
    """
    payload    = state.get("payload")
    whiteboard: WhiteboardState = state.get("whiteboard") or WhiteboardState()
    wb_dict    = whiteboard.model_dump()
    user_id    = state.get("user_id") or "default_user"

    # ── Unpack payload ────────────────────────────────────────────────────────
    if isinstance(payload, SupervisorToMemoryManagerPayload):
        candidate_instruction = payload.candidate_instruction
        source_context        = payload.source_context or "Supervisor-detected preference"
    elif isinstance(payload, dict) and "candidate_instruction" in payload:
        candidate_instruction = payload["candidate_instruction"]
        source_context        = payload.get("source_context", "Supervisor-detected preference")
    else:
        fact = "[MemoryManager] Error: invalid or missing payload."
        facts = list(wb_dict.get("established_facts") or [])
        facts.append(fact)
        wb_dict["established_facts"] = facts
        return {
            "whiteboard":  WhiteboardState(**wb_dict),
            "action_type": "supervisor_loop",
            "payload": MemoryManagerToSupervisorPayload(
                decision="rejected",
                action="rejected",
                reason="Invalid payload received by Memory Manager.",
            ),
        }

    print(f"[MemoryManager] Evaluating candidate: '{candidate_instruction[:100]}'")

    # ── Fetch current Global Memory (for deduplication context) ──────────────
    try:
        current_memory_dict = fetch_global_memory(user_id)
        current_memory_str  = format_for_prompt(current_memory_dict) if current_memory_dict else "No memories stored yet."
    except Exception:
        current_memory_str = "Could not retrieve current memory."

    # ── Build LLM call ────────────────────────────────────────────────────────
    llm = ChatGroq(
        model=load_config()["llm"]["model_name"],
        temperature=load_config()["llm"]["temperature"],
        max_tokens=load_config()["llm"]["max_tokens"],
        
        api_key=os.environ.get("GROQ_API_KEY_FORMATTER"),
    )

    structured_llm = llm.with_structured_output(MemoryRecord)

    system_prompt = MEMORY_MANAGER_SYSTEM_PROMPT.format(
        current_memory=current_memory_str
    )

    human_message = (
        f"Candidate instruction to evaluate:\n\n"
        f"\"{candidate_instruction}\"\n\n"
        f"Source context: {source_context}\n\n"
        f"Evaluate and output a MemoryRecord decision."
    )

    try:
        record: MemoryRecord = structured_llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_message),
        ])
        print(f"[MemoryManager] LLM decision: {record.decision}")

    except Exception as e:
        fact = f"[MemoryManager] LLM evaluation failed: {e}"
        facts = list(wb_dict.get("established_facts") or [])
        facts.append(fact)
        wb_dict["established_facts"] = facts
        return {
            "whiteboard":  WhiteboardState(**wb_dict),
            "action_type": "supervisor_loop",
            "payload": MemoryManagerToSupervisorPayload(
                decision="rejected",
                action="rejected",
                reason=str(e),
            ),
        }

    # ── Branch: REJECT ────────────────────────────────────────────────────────
    if record.decision == "reject":
        reason = record.rejection_reason or "Not a persistent user preference."
        fact = f"[Memory Rejected] '{candidate_instruction[:60]}...' — Reason: {reason}"
        facts = list(wb_dict.get("established_facts") or [])
        facts.append(fact)
        wb_dict["established_facts"] = facts
        print(f"[MemoryManager] Rejected: {reason}")

        return {
            "whiteboard":  WhiteboardState(**wb_dict),
            "action_type": "supervisor_loop",
            "payload": MemoryManagerToSupervisorPayload(
                decision="rejected",
                action="rejected",
                reason=reason,
            ),
        }

    # ── Branch: ACCEPT ────────────────────────────────────────────────────────
    # Validate category (guard against LLM hallucinating a bad category)
    if record.category not in VALID_CATEGORIES:
        fact = f"[MemoryManager] Invalid category '{record.category}' from LLM — memory not saved."
        facts = list(wb_dict.get("established_facts") or [])
        facts.append(fact)
        wb_dict["established_facts"] = facts
        return {
            "whiteboard":  WhiteboardState(**wb_dict),
            "action_type": "supervisor_loop",
            "payload": MemoryManagerToSupervisorPayload(
                decision="rejected",
                action="rejected",
                reason=f"LLM produced invalid category: '{record.category}'.",
            ),
        }

    # Write to MongoDB
    db_result = save_global_memory(
        user_id      = user_id,
        category     = record.category,
        memory_key   = record.memory_key,
        memory_value = record.memory_value,
    )

    if db_result["status"] == "rejected":
        fact = f"[Memory Write Failed] key='{record.memory_key}' — {db_result['reason']}"
        db_action = "rejected"
    else:
        db_action = db_result.get("action", "saved")
        fact = (
            f"[Memory Saved] [{record.category}] key='{record.memory_key}' "
            f"value='{record.memory_value}' (action={db_action})"
        )

    facts = list(wb_dict.get("established_facts") or [])
    facts.append(fact)
    wb_dict["established_facts"] = facts

    print(f"[MemoryManager] {fact}")

    return {
        "whiteboard":  WhiteboardState(**wb_dict),
        "action_type": "supervisor_loop",
        "payload": MemoryManagerToSupervisorPayload(
            decision     = "accepted",
            action       = db_action,
            category     = record.category,
            memory_key   = record.memory_key,
            memory_value = record.memory_value,
            reason       = None,
        ),
    }
