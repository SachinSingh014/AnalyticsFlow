from src.core.config import load_config
"""
src/agents/interaction.py

The Interaction Agent — the front-door of the system.

Responsibilities:
  1. Classify the user's intent as analytical or out-of-domain.
  2. Extract the analytical goal and detected constraints.
  3. Extract a list of raw concepts (column names, dataset names, domain terms)
     mentioned by the user for the Context Hydrator to resolve.

The Interaction Agent no longer attempts to resolve dataset filenames itself.
That responsibility has been moved entirely to the Context Hydrator Node,
which uses deterministic lookups (MongoDB registry + inverted column index)
to convert fuzzy concepts into exact filenames.
"""

import os
import json
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field
from typing import Literal

from src.schemas.state_models import AgentState
from src.schemas.envelopes import (
    InteractionClassification,
    InteractionToSupervisorPayload,
)
from src.core.middleware import capture_event
from src.core.connections import get_dataset_registry, seed_dataset_registry


# ─────────────────────────────────────────────────────────────────────────────
# LLM Output Schema
# ─────────────────────────────────────────────────────────────────────────────

class InteractionClassificationWithConcepts(BaseModel):
    """
    The Interaction Agent's structured output.
    Extracts concepts (not filenames) — the Context Hydrator resolves these later.
    """
    action_type: Literal["execute_analytical_goal", "reject_out_of_domain"] = Field(
        description="Must be 'execute_analytical_goal' for data analysis tasks, or 'reject_out_of_domain' for unrelated questions."
    )
    extracted_goal: str = Field(
        default="",
        description="The strict analytical goal extracted from the user's prompt. Empty for rejections."
    )
    detected_constraints: list[str] = Field(
        default_factory=list,
        description="Any filters, formatting rules, or constraints detected in the prompt."
    )
    extracted_concepts: list[str] = Field(
        default_factory=list,
        description=(
            "A list of raw nouns, domain terms, column names, or dataset names the user mentioned. "
            "Examples: ['sales rep', 'revenue', 'hackathon data', 'accuracy', 'q3 sales']. "
            "Do NOT attempt to resolve these to filenames — just extract what was said."
        )
    )
    rejection_category: str = Field(
        default="",
        description="Category of rejection e.g. 'general_chat'. Only for reject_out_of_domain."
    )
    rejection_reason: str = Field(
        default="",
        description="Why this system cannot handle the request. Only for reject_out_of_domain."
    )
    suggested_redirect: str = Field(
        default="",
        description="What the user should ask instead. Only for reject_out_of_domain."
    )


# ─────────────────────────────────────────────────────────────────────────────
# System Prompt Template
# ─────────────────────────────────────────────────────────────────────────────

INTERACTION_SYSTEM_PROMPT = """You are the Interaction Agent for a Data Analysis Multi-Agent system.
Your job is to act as a strict gateway. You receive a user's prompt and must classify it into one of two categories:

1. 'execute_analytical_goal': The user is asking a data-related question, requesting an analysis, querying a document, OR stating a formatting preference/rule (e.g. "I prefer pie charts", "Always output tables").
2. 'reject_out_of_domain': The user is asking for something completely unrelated (e.g., creative writing, general trivia, coding a non-data app).

## Conversation History (for understanding follow-up messages)
Use the conversation history to understand what the user is referring to.
For example, if a previous assistant message listed 5 analysis options and the user says "do option 5",
extract the 5th option as the new analytical goal.

{history_block}

## Concept Extraction Rules
Extract ALL nouns, domain terms, dataset names, and column names the user mentions into `extracted_concepts`.
- Extract the exact words the user used, lowercased (e.g., "sales rep", "revenue", "accuracy column", "hackathon data").
- Also extract any concepts from the conversation history that are relevant to the current request.
- Do NOT try to map them to file names — another system will handle that.
- If a follow-up references "option 2" or "the second analysis", resolve it from the history and extract the underlying concept names.

## STRICT Output Rules
You MUST output a valid JSON object. No markdown, no explanation — ONLY raw JSON.
The JSON object MUST use these EXACT field names:

{schema_instructions}

Example of valid output:
{{"action_type": "execute_analytical_goal", "extracted_goal": "compare average revenue per sales rep", "detected_constraints": [], "extracted_concepts": ["sales rep", "revenue"], "rejection_category": "", "rejection_reason": "", "suggested_redirect": ""}}
"""


# ─────────────────────────────────────────────────────────────────────────────
# Interaction Node
# ─────────────────────────────────────────────────────────────────────────────

@capture_event(agent_name="InteractionAgent", action_type="AGENT_THINKING")
def interaction_node(state: AgentState) -> AgentState:
    if not load_config()["agents"].get("interaction_agent", True):
        return {**state, "action_type": "execute_analytical_goal", "payload": {"extracted_goal": state.get("user_original_prompt", ""), "detected_constraints": [], "dataset_references": [], "extracted_concepts": []}}

    """
    LangGraph node for the Interaction Agent.

    Flow:
      1. Seed the dataset registry (first-run only).
      2. Fetch recent conversation history from sliding window.
      3. Build the system prompt with schema + history injected.
      4. Call LLM and get raw JSON.
      5. Manually parse JSON into InteractionClassificationWithConcepts.
      6. Build and return InteractionToSupervisorPayload with extracted_concepts
         (the Context Hydrator will resolve these to filenames in the next step).
    """
    from src.memory.sliding_window import fetch_recent_messages, format_for_prompt

    user_prompt = state["user_original_prompt"]
    session_id  = state.get("session_id", "default_sess")

    # ── Step 1: Seed registry ─────────────────────────────────────────────────
    seed_dataset_registry()

    # ── Step 2: Fetch recent conversation history ─────────────────────────────
    recent_msgs = fetch_recent_messages(session_id)
    history_str = format_for_prompt(recent_msgs)
    history_block = (
        f"Recent conversation:\n{history_str}"
        if history_str and history_str != "No recent conversation history."
        else "No prior conversation history."
    )

    # ── Step 3: Build schema string for prompt injection ──────────────────────
    schema_str = json.dumps(InteractionClassificationWithConcepts.model_json_schema(), indent=2)

    # ── Step 4: Call LLM with raw JSON output ────────────────────────────────
    llm = ChatGroq(
        model=load_config()["llm"]["model_name"],
        temperature=load_config()["llm"]["temperature"],
        max_tokens=load_config()["llm"]["max_tokens"],
        
        api_key=os.environ.get("GROQ_API_KEY_INTERACTION"),
    )

    messages = [
        SystemMessage(content=INTERACTION_SYSTEM_PROMPT.format(
            schema_instructions=schema_str,
            history_block=history_block,
        )),
        HumanMessage(content=f"User's Latest Prompt: {user_prompt}"),
    ]

    raw_response = llm.invoke(messages)
    raw_text = raw_response.content.strip()

    # ── Step 5: Parse JSON manually — resilient fallback on failure ───────────
    result: InteractionClassificationWithConcepts
    try:
        if raw_text.startswith("```"):
            raw_text = raw_text.split("```")[1]
            if raw_text.startswith("json"):
                raw_text = raw_text[4:]
        parsed = json.loads(raw_text)
        result = InteractionClassificationWithConcepts(**parsed)
    except Exception:
        # Graceful fallback: treat as analytical goal with the raw prompt
        result = InteractionClassificationWithConcepts(
            action_type="execute_analytical_goal",
            extracted_goal=user_prompt,
            detected_constraints=[],
            extracted_concepts=[],
        )

    # ── Step 6: Build the correct return payload ──────────────────────────────
    if result.action_type == "execute_analytical_goal":
        from src.schemas.envelopes import InteractionToSupervisorPayload
        payload = InteractionToSupervisorPayload(
            user_original_prompt = user_prompt,
            extracted_goal       = result.extracted_goal or user_prompt,
            detected_constraints = result.detected_constraints,
            dataset_references   = [],            # Context Hydrator fills this
            extracted_concepts   = result.extracted_concepts,
        )
        return {
            "action_type": "execute_analytical_goal",
            "payload":     payload,
        }
    else:
        from src.schemas.envelopes import InteractionToFormatterPayload
        payload = InteractionToFormatterPayload(
            user_original_prompt = user_prompt,
            rejection_category   = result.rejection_category or "out_of_domain",
            rejection_reason     = result.rejection_reason or "This request is outside the scope of data analytics.",
            suggested_redirect   = result.suggested_redirect or "Try asking about your datasets or requesting a specific analysis.",
        )
        return {
            "action_type": "reject_out_of_domain",
            "payload":     payload,
        }
