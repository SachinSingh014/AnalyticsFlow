from src.core.config import load_config
"""
src/agents/semantic_retriever.py

The Semantic Retriever Agent — the Qualitative Analyst of the system.

Responsibilities:
  1. Receive a qualitative analytical goal and a dataset_id from the Supervisor.
  2. Use the local RAG pipeline (data_ingestion.retrieval.query) to retrieve
     the most relevant semantic chunks from Qdrant — scoped strictly to the
     authorized dataset_id.
  3. Feed the raw chunks + goal to an LLM for evidence-grounded synthesis.
  4. Return a typed SemanticRetrieverToSupervisorPayload with structured
     findings and full citation provenance.

Context Access (strictly sandboxed per context_access_for_agents.txt):
  ALLOWED : RAG chunks (retrieved locally), Analytical State (search goal only)
  BLOCKED : Dataset Metadata, Chat Memory, Global Memory

This agent does NOT:
  - Perform numerical computation (that's Code Executor).
  - Modify the Whiteboard (only Supervisor does that).
  - Write to the RAG/Qdrant database (that's the ingestion pipeline).
  - Orchestrate other agents (that's Supervisor).
"""

import os
import json
import logging
from typing import List

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from src.schemas.state_models import AgentState, WhiteboardState
from src.schemas.envelopes import (
    SupervisorToSemanticRetrieverPayload,
    SemanticRetrieverToSupervisorPayload,
    SemanticFinding,
    EvidenceItem,
)
from src.core.middleware import capture_event

# Import the local RAG pipeline retrieval function
from data_ingestion.retrieval import query as rag_query

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Synthesis System Prompt
# ─────────────────────────────────────────────────────────────────────────────

SYNTHESIS_PROMPT = """You are the Semantic Retriever — a qualitative analyst.

Your ONLY job is to synthesize the retrieved text chunks into structured findings.

## Strict Rules
1. Every finding MUST be supported by evidence from the retrieved chunks below.
2. Do NOT invent facts. If the chunks do not address the question, say so.
3. If two chunks CONTRADICT each other, preserve both perspectives in findings — do NOT pick one.
4. Do NOT perform numerical calculations. If a chunk mentions a number, you may quote it, but do not compute.
5. Keep findings concise and factual. Do not speculate beyond what the text says.
6. Output ONLY valid JSON matching the schema below. No markdown, no prose.

## Schema
{{
  "findings": [
    {{
      "finding": "<The qualitative conclusion grounded in evidence>",
      "evidence": [
        {{
          "file": "<filename>",
          "page_or_row": "<page/row/sheet>",
          "excerpt": "<Exact quoted text from the chunk>"
        }}
      ]
    }}
  ]
}}

If no chunks are relevant to the question, output:
{{"findings": []}}

## Analytical Goal
{goal}

## Retrieved Chunks
{chunks}
"""


# ─────────────────────────────────────────────────────────────────────────────
# Helper: format retrieved nodes into prompt-friendly text
# ─────────────────────────────────────────────────────────────────────────────

def _format_chunks_for_prompt(nodes) -> str:
    """Convert llama-index NodeWithScore objects into a numbered string for the prompt."""
    if not nodes:
        return "No chunks retrieved."

    lines = []
    for i, node in enumerate(nodes, 1):
        meta = node.metadata or {}
        file_name   = meta.get("file_name", "unknown")
        page_or_row = meta.get("page_number", meta.get("sheet_name", meta.get("row_number", "N/A")))
        score       = round(node.get_score() or 0.0, 4)

        lines.append(
            f"[Chunk {i}] File: {file_name} | Location: {page_or_row} | Relevance Score: {score}\n"
            f"{node.text.strip()}"
        )
    return "\n\n---\n\n".join(lines)


def _parse_llm_output(raw: str, goal: str, nodes) -> SemanticRetrieverToSupervisorPayload:
    """Parse LLM JSON output into the typed return envelope."""
    try:
        # Strip markdown fences if present
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("```")[1]
            if cleaned.startswith("json"):
                cleaned = cleaned[4:]
        cleaned = cleaned.strip()

        data = json.loads(cleaned)
        raw_findings: List[dict] = data.get("findings", [])

        if not raw_findings:
            return SemanticRetrieverToSupervisorPayload(
                status="no_relevant_evidence",
                analytical_goal=goal,
                findings=[],
                retrieval_metadata={"chunks_retrieved": len(nodes)},
            )

        findings = []
        for f in raw_findings:
            evidence_items = [
                EvidenceItem(
                    file=e.get("file", "unknown"),
                    page_or_row=str(e.get("page_or_row", "N/A")),
                    excerpt=e.get("excerpt", ""),
                )
                for e in f.get("evidence", [])
            ]
            findings.append(
                SemanticFinding(
                    finding=f.get("finding", ""),
                    evidence=evidence_items,
                )
            )

        return SemanticRetrieverToSupervisorPayload(
            status="success",
            analytical_goal=goal,
            findings=findings,
            retrieval_metadata={"chunks_retrieved": len(nodes), "findings_count": len(findings)},
        )

    except Exception as e:
        logger.error(f"SemanticRetriever: Failed to parse LLM output: {e}")
        return SemanticRetrieverToSupervisorPayload(
            status="failure",
            analytical_goal=goal,
            findings=[],
            error_details=f"LLM output parse failed: {e}",
        )


# ─────────────────────────────────────────────────────────────────────────────
# Semantic Retriever Node
# ─────────────────────────────────────────────────────────────────────────────

@capture_event(agent_name="SemanticRetriever", action_type="TOOL_CALL")
def semantic_retriever_node(state: AgentState) -> AgentState:
    if not load_config()["agents"].get("semantic_retriever", True):
        from src.schemas.envelopes import SemanticRetrieverToSupervisorPayload
        return {**state, "action_type": "supervisor_loop", "payload": SemanticRetrieverToSupervisorPayload(status="failure", analytical_goal="Unknown", findings=[], error_details="Semantic Retriever disabled in settings")}

    """
    LangGraph node for the Semantic Retriever Agent.

    Two-phase execution:
      Phase 1 (Retrieve): Call data_ingestion.retrieval.query() to pull top-K
                          relevant chunks from local Qdrant, scoped to dataset_id.
      Phase 2 (Synthesize): Feed chunks to LLM to produce structured findings
                            with full citation provenance.
    """
    payload    = state.get("payload")
    whiteboard: WhiteboardState = state.get("whiteboard") or WhiteboardState()

    # ── Resolve input payload ─────────────────────────────────────────────────
    if isinstance(payload, SupervisorToSemanticRetrieverPayload):
        goal             = payload.analytical_goal
        dataset_id       = payload.dataset_id
        dataset_filename = payload.dataset_filename
        top_k            = payload.top_k
    elif isinstance(payload, dict) and "analytical_goal" in payload and "dataset_id" in payload:
        goal             = payload.get("analytical_goal", "")
        dataset_id       = payload.get("dataset_id", "")
        dataset_filename = payload.get("dataset_filename", "")
        top_k            = payload.get("top_k", 5)
    else:
        # Fallback — cannot proceed without a dataset_id
        logger.error("SemanticRetriever: No valid payload received.")
        wb_dict = whiteboard.model_dump()
        wb_dict["current_blockers"] = "SemanticRetriever received no valid payload from Supervisor."
        wb_dict["status"] = "planning"
        return {
            "whiteboard": WhiteboardState(**wb_dict),
            "payload": SemanticRetrieverToSupervisorPayload(
                status="failure",
                analytical_goal="Unknown",
                error_details="No valid SupervisorToSemanticRetrieverPayload received.",
            ),
            "action_type": "supervisor_loop",
        }

    logger.info(f"SemanticRetriever: Goal='{goal}' | Dataset={dataset_id} | top_k={top_k}")
    print(f"[SemanticRetriever] Searching '{dataset_filename}' ({dataset_id}) for: {goal[:80]}")

    # ── ACCESS CONTROL: Enforce session-scoped dataset isolation ──────────────
    # The whiteboard.active_datasets is the ONLY source of truth for what
    # this session is allowed to query. Reject any dataset_id not in it.
    allowed_dataset_ids = whiteboard.active_datasets or []
    if dataset_id and dataset_id not in allowed_dataset_ids:
        logger.error(
            f"SemanticRetriever: BLOCKED — dataset_id '{dataset_id}' is not in this "
            f"session's active_datasets: {allowed_dataset_ids}"
        )
        print(f"[SemanticRetriever] ⛔ ACCESS DENIED: '{dataset_id}' not in session active_datasets.")
        wb_dict = whiteboard.model_dump()
        wb_dict["current_blockers"] = (
            f"Access denied: dataset '{dataset_id}' has not been loaded into this chat session. "
            "The user must explicitly reference the dataset in this conversation first."
        )
        wb_dict["status"] = "planning"
        return {
            "whiteboard": WhiteboardState(**wb_dict),
            "payload": SemanticRetrieverToSupervisorPayload(
                status="failure",
                analytical_goal=goal,
                error_details=f"Session isolation violation: dataset_id '{dataset_id}' not authorized for this session.",
            ),
            "action_type": "supervisor_loop",
        }

    # ── Phase 1: Retrieve chunks from local Qdrant ────────────────────────────
    try:
        nodes = rag_query(text=goal, dataset_id=dataset_id, top_k=top_k)
        logger.info(f"SemanticRetriever: Retrieved {len(nodes)} chunks.")
    except Exception as e:
        logger.error(f"SemanticRetriever: RAG retrieval failed: {e}")
        output_payload = SemanticRetrieverToSupervisorPayload(
            status="failure",
            analytical_goal=goal,
            error_details=f"RAG retrieval error: {e}",
        )
        wb_dict = whiteboard.model_dump()
        wb_dict["current_blockers"] = f"Semantic Retriever RAG failure: {str(e)[:200]}"
        wb_dict["status"] = "planning"
        return {
            "whiteboard": WhiteboardState(**wb_dict),
            "payload":    output_payload,
            "action_type": "supervisor_loop",
        }

    if not nodes:
        print("[SemanticRetriever] No relevant chunks found.")
        output_payload = SemanticRetrieverToSupervisorPayload(
            status="no_relevant_evidence",
            analytical_goal=goal,
            findings=[],
            retrieval_metadata={"chunks_retrieved": 0},
        )
        wb_dict = whiteboard.model_dump()
        wb_dict["established_facts"] = (wb_dict.get("established_facts") or []) + [
            f"[Semantic Retriever] No relevant evidence found in '{dataset_filename}' for: {goal}"
        ]
        wb_dict["status"] = "planning"
        return {
            "whiteboard": WhiteboardState(**wb_dict),
            "payload":    output_payload,
            "action_type": "supervisor_loop",
        }

    # ── Phase 2: LLM synthesis ────────────────────────────────────────────────
    chunk_text = _format_chunks_for_prompt(nodes)

    synthesis_messages = [
        SystemMessage(content=SYNTHESIS_PROMPT.format(
            goal=goal,
            chunks=chunk_text,
        )),
        HumanMessage(content="Synthesize the findings now. Output JSON only."),
    ]

    try:
        llm = ChatGroq(
            model=load_config()["llm"]["model_name"],
        temperature=load_config()["llm"]["temperature"],
        max_tokens=load_config()["llm"]["max_tokens"],
        
            api_key=os.environ.get("GROQ_API_KEY_SUPERVISOR"),
        )
        ai_response = llm.invoke(synthesis_messages)
        output_payload = _parse_llm_output(ai_response.content, goal, nodes)
    except Exception as e:
        logger.error(f"SemanticRetriever: LLM synthesis failed: {e}")
        output_payload = SemanticRetrieverToSupervisorPayload(
            status="failure",
            analytical_goal=goal,
            error_details=f"LLM synthesis error: {e}",
        )

    # ── Update whiteboard with findings ───────────────────────────────────────
    wb_dict = whiteboard.model_dump()
    existing_facts = wb_dict.get("established_facts") or []

    if output_payload.status == "success":
        for sf in output_payload.findings:
            citations = "; ".join(
                f"[{e.file}, {e.page_or_row}]" for e in sf.evidence
            )
            existing_facts.append(
                f"[Semantic Retriever] Finding: {sf.finding} | Citations: {citations}"
            )
        wb_dict["current_blockers"] = None
        print(f"[SemanticRetriever] Synthesized {len(output_payload.findings)} finding(s).")
    elif output_payload.status == "no_relevant_evidence":
        existing_facts.append(
            f"[Semantic Retriever] No relevant evidence found in '{dataset_filename}' for: {goal}"
        )
    else:
        wb_dict["current_blockers"] = (
            f"Semantic Retriever failed: {output_payload.error_details or 'Unknown error'}"
        )

    wb_dict["established_facts"] = existing_facts
    wb_dict["status"] = "planning"

    return {
        "whiteboard":  WhiteboardState(**wb_dict),
        "payload":     output_payload,
        "action_type": "supervisor_loop",
    }
