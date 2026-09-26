"""
src/agents/interaction.py

The Interaction Agent — the front-door of the system.

Responsibilities:
  1. Classify the user's intent as analytical or out-of-domain.
  2. Extract the analytical goal and detected constraints.
  3. Resolve any fuzzy dataset mentions (e.g. "hackathon data") into exact
     filenames (e.g. "ai_hackathon_metrics.csv") via the MongoDB Dataset Registry.
  4. Pass a fully resolved InteractionToSupervisorPayload to the Supervisor
     so no downstream agent ever needs to guess a filename.

The Interaction Agent is the ONLY agent allowed to touch the Dataset Registry.
All downstream agents (Supervisor, Code Executor, Data Strategist) receive
exact, verified filenames and never perform their own alias resolution.
"""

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
# Extended classification schema with alias extraction
# ─────────────────────────────────────────────────────────────────────────────

class InteractionClassificationWithAlias(BaseModel):
    """Extended classification that also extracts a dataset alias from the user's prompt."""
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
    extracted_dataset_alias: str = Field(
        default="",
        description="The dataset alias from the known list that the user is referring to. Leave empty if no dataset is mentioned."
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

1. 'execute_analytical_goal': The user is asking a data-related question, requesting an analysis, a chart, or querying a document.
2. 'reject_out_of_domain': The user is asking for something completely unrelated (e.g., creative writing, general trivia, coding a non-data app).

## Conversation History (for understanding follow-up messages)
Use the conversation history to understand what the user is referring to.
For example, if a previous assistant message listed 5 analysis options and the user says "do option 5",
extract the 5th option as the new analytical goal.

{history_block}

## Dataset Alias Rules
The following datasets are available in this system. Their exact aliases are:
{available_aliases}

If the user mentions any data in their request OR the conversation history references a dataset,
extract that alias EXACTLY as it appears in the list above into the `extracted_dataset_alias` field.
If no dataset is mentioned anywhere, leave `extracted_dataset_alias` as an empty string.

## STRICT Output Rules
You MUST output a valid JSON object. No markdown, no explanation — ONLY raw JSON.
The JSON object MUST use these EXACT field names:

{schema_instructions}

Example of valid output:
{{"action_type": "execute_analytical_goal", "extracted_goal": "average accuracy per model type", "detected_constraints": [], "extracted_dataset_alias": "hackathon data", "rejection_category": "", "rejection_reason": "", "suggested_redirect": ""}}
"""


# ─────────────────────────────────────────────────────────────────────────────
# Interaction Node
# ─────────────────────────────────────────────────────────────────────────────

@capture_event(agent_name="InteractionAgent", action_type="AGENT_THINKING")
def interaction_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Interaction Agent.

    Flow:
      1. Fetch dataset registry from MongoDB (with DEFAULT_REGISTRY fallback).
      2. Seed the registry if this is the first startup.
      3. Fetch recent conversation history from sliding window.
      4. Inject alias list + schema + history into the LLM's system prompt.
      5. LLM outputs raw JSON which we manually parse (more robust than json_mode).
      6. Python resolves alias → exact filename via registry lookup.
      7. Return fully resolved payload to the graph.
    """
    from src.memory.sliding_window import fetch_recent_messages, format_for_prompt

    user_prompt = state["user_original_prompt"]
    session_id  = state.get("session_id", "default_sess")

    # ── Step 1: Fetch & seed registry ────────────────────────────────────────
    seed_dataset_registry()
    dataset_registry: dict = get_dataset_registry()
    available_aliases = list(dataset_registry.keys())
    aliases_formatted = "\n".join(f"  - {a}" for a in available_aliases)

    # ── Step 2: Fetch recent conversation history ─────────────────────────────
    recent_msgs = fetch_recent_messages(session_id)
    history_str = format_for_prompt(recent_msgs)
    history_block = (
        f"Recent conversation:\n{history_str}"
        if history_str and history_str != "No recent conversation history."
        else "No prior conversation history."
    )

    # ── Step 3: Build schema string for prompt injection ──────────────────────
    schema_str = json.dumps(InteractionClassificationWithAlias.model_json_schema(), indent=2)

    # ── Step 4: Call LLM with raw JSON output (NOT with_structured_output) ────
    # Using raw ChatGroq instead of with_structured_output avoids all the
    # json_mode / function-calling compatibility issues with open-source models.
    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0.0,
    )

    messages = [
        SystemMessage(content=INTERACTION_SYSTEM_PROMPT.format(
            available_aliases=aliases_formatted,
            schema_instructions=schema_str,
            history_block=history_block,
        )),
        HumanMessage(content=f"User's Latest Prompt: {user_prompt}"),
    ]

    raw_response = llm.invoke(messages)
    raw_text = raw_response.content.strip()

    # ── Step 5: Parse JSON manually — resilient fallback on failure ───────────
    result: InteractionClassificationWithAlias | None = None
    try:
        # Strip any accidental markdown fences the model might wrap around output
        if raw_text.startswith("```"):
            raw_text = raw_text.split("```")[1]
            if raw_text.startswith("json"):
                raw_text = raw_text[4:]
        parsed = json.loads(raw_text)
        result  = InteractionClassificationWithAlias(**parsed)
    except Exception:
        # Graceful fallback: treat as analytical goal with the raw prompt
        result = InteractionClassificationWithAlias(
            action_type="execute_analytical_goal",
            extracted_goal=user_prompt,
            detected_constraints=[],
            extracted_dataset_alias="",
        )

    # ── Step 6: Resolve alias → exact filename ────────────────────────────────
    resolved_filenames: list[str] = []
    alias = (result.extracted_dataset_alias or "").strip().lower()
    if alias and alias in dataset_registry:
        resolved_filenames = [dataset_registry[alias]]

    # ── Step 7: Build the correct return payload ──────────────────────────────
    if result.action_type == "execute_analytical_goal":
        from src.schemas.envelopes import InteractionToSupervisorPayload
        payload = InteractionToSupervisorPayload(
            user_original_prompt = user_prompt,
            extracted_goal       = result.extracted_goal or user_prompt,
            detected_constraints = result.detected_constraints,
            dataset_references   = resolved_filenames,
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
