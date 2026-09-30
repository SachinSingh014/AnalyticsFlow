from src.core.config import get_agent_config
# -*- coding: utf-8 -*-
"""
src/agents/report_agent.py

Report Agent (Agent 7) - LangGraph Node

This agent converts validated analytical results into a professional,
management-readable Word document.

Responsibilities:
  - Receive SupervisorToReportAgentPayload from the Supervisor
  - Use an LLM to write all 11 required report sections
  - Pass the structured content to the deterministic DOCX generator
  - Return a ReportAgentToSupervisorPayload with the artifact path

This agent does NOT:
  - Perform any data analysis
  - Access Global Memory independently
  - Modify the whiteboard directly
  - Invent findings not present in validated_facts

Architecture:
    SUPERVISOR
        |
    SupervisorToReportAgentPayload
    (validated_facts, chart_paths, dataset_names)
        |
        v
    Report Agent LLM
    (Structured output: ReportSection - 11 fields enforced by Pydantic)
        |
        v
    docx_generator.py (deterministic)
        |
        v
    scratch/reports/<report_id>.docx
        |
        v
    ReportAgentToSupervisorPayload -> Supervisor
"""

import os
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from src.schemas.state_models import AgentState, WhiteboardState
from src.schemas.envelopes import (
    SupervisorToReportAgentPayload,
    ReportSection,
    ReportAgentToSupervisorPayload,
)
from src.tools.reporting.docx_generator import generate_docx, ReportContent
from src.core.middleware import capture_event


# ---------------------------------------------------------
# System Prompt
# ---------------------------------------------------------

REPORT_AGENT_SYSTEM_PROMPT = """You are the Report Agent in a Data Analysis Multi-Agent System.

Your ONLY job is to convert validated analytical results into a professional,
clearly written report that a non-technical user (e.g. management) can understand.

## STRICT RULES:

### On Content Integrity:
- The validated_facts you receive are the SOLE source of truth.
- You are STRICTLY FORBIDDEN from inventing, extrapolating, or adding ANY findings
  not explicitly present in the validated_facts.
- If the validated_facts say "Revenue: $49,969", you write "$49,969". Not "$50,000".
- You may NOT invent business reasons for trends unless the validated analysis proved them.
- You may simplify technical language, but you MUST NOT change the conclusion.

### On Structure:
You must produce ALL 11 sections. Every field is mandatory. No field may be empty or vague.

1. title          - Formal, professional report title.
2. executive_summary - 2-4 sentence non-technical TL;DR for management.
3. objective      - 1-2 sentences defining the original analytical goal.
4. data_used      - Summary of dataset names and scope provided.
5. method         - Plain-English description of how the analysis was performed.
                    Translate jargon (e.g., "correlation coefficient") into plain language.
6. key_findings   - List of bullet items extracted STRICTLY from validated_facts.
                    Each item is one clear factual finding.
7. detailed_results - Full narrative of all metrics, numbers, and comparisons from the facts.
8. interpretation - Contextualize the findings. Do NOT invent causal explanations.
9. important_observations - Anomalies, data limitations, or qualifications.
10. conclusion    - 2-3 sentence wrap-up summarizing the overall picture.

### On Language:
- Write for a smart non-technical reader. Avoid jargon.
- Use plain, confident, direct language.
- Do not mention "agents", "LLMs", "JSON", "whiteboard", or "pipelines".
- Do not say "I was asked to..." — write as a professional analyst.
"""


# ---------------------------------------------------------
# Report Agent Node
# ---------------------------------------------------------

@capture_event(agent_name="ReportAgent", action_type="AGENT_THINKING")
def report_agent_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Report Agent.

    1. Unpacks the SupervisorToReportAgentPayload.
    2. Calls the LLM with a structured output schema (ReportSection) to
       generate all 11 report sections.
    3. Passes the result to docx_generator to produce the .docx file.
    4. Appends [Report Artifact] to established_facts.
    5. Returns to Supervisor via supervisor_loop.
    """
    payload    = state.get("payload")
    whiteboard: WhiteboardState = state.get("whiteboard") or WhiteboardState()
    wb_dict    = whiteboard.model_dump()

    # ── Unpack payload ────────────────────────────────────────────────────────
    if isinstance(payload, SupervisorToReportAgentPayload):
        analytical_goal     = payload.analytical_goal
        validated_facts     = payload.validated_facts
        chart_paths         = payload.chart_paths or []
        dataset_names       = payload.dataset_names or []
        format_instructions = payload.report_format_instructions or "standard management report"
        memory_context      = payload.relevant_memory_context or "None"
    elif isinstance(payload, dict) and "analytical_goal" in payload and "validated_facts" in payload:
        analytical_goal     = payload["analytical_goal"]
        validated_facts     = payload["validated_facts"]
        chart_paths         = payload.get("chart_paths", [])
        dataset_names       = payload.get("dataset_names", [])
        format_instructions = payload.get("report_format_instructions", "standard management report")
        memory_context      = payload.get("relevant_memory_context", "None")
    else:
        error_fact = "[ReportAgent] Error: invalid or missing payload. Supervisor must provide SupervisorToReportAgentPayload."
        facts = list(wb_dict.get("established_facts") or [])
        facts.append(error_fact)
        wb_dict["established_facts"] = facts
        return {
            "whiteboard":  WhiteboardState(**wb_dict),
            "action_type": "supervisor_loop",
            "payload": ReportAgentToSupervisorPayload(
                status="error",
                error="Invalid report payload received by Report Agent.",
            ),
        }

    print(f"[ReportAgent] Generating report for: '{analytical_goal}'")
    print(f"[ReportAgent] Facts count: {len(validated_facts)}, Charts: {len(chart_paths)}")

    # ── Build human message ───────────────────────────────────────────────────
    facts_text    = "\n".join(f"  - {f}" for f in validated_facts) if validated_facts else "  - No facts provided."
    datasets_text = ", ".join(dataset_names) if dataset_names else "Not specified"
    charts_text   = "\n".join(f"  - {p}" for p in chart_paths) if chart_paths else "  - None"

    human_message = f"""## Analytical Goal:
{analytical_goal}

## Validated Facts (SOLE SOURCE OF TRUTH — do not deviate from these):
{facts_text}

## Datasets Analyzed:
{datasets_text}

## Chart Artifacts Generated (absolute paths, will be embedded in the report):
{charts_text}

## Report Format Instructions:
{format_instructions}

## Relevant User Preferences (from memory):
{memory_context}

Now produce all 11 report sections in the required JSON format.
Remember: every number in key_findings and detailed_results must come
VERBATIM from the Validated Facts above."""

    # ── Call LLM with structured output ──────────────────────────────────────
    llm = ChatGroq(
        model=get_agent_config("report_agent")["model"],
        temperature=get_agent_config("report_agent")["temperature"],
        max_tokens=get_agent_config("report_agent")["max_tokens"],
        
        
        api_key=os.environ.get("GROQ_API_KEY_FORMATTER"),  # Reuse formatter key
    )

    structured_llm = llm.with_structured_output(ReportSection)

    try:
        report_sections: ReportSection = structured_llm.invoke([
            SystemMessage(content=REPORT_AGENT_SYSTEM_PROMPT),
            HumanMessage(content=human_message),
        ])
        print(f"[ReportAgent] LLM structured output received: '{report_sections.title}'")

    except Exception as e:
        error_fact = f"[ReportAgent] LLM call failed: {e}"
        facts = list(wb_dict.get("established_facts") or [])
        facts.append(error_fact)
        wb_dict["established_facts"] = facts
        return {
            "whiteboard":  WhiteboardState(**wb_dict),
            "action_type": "supervisor_loop",
            "payload": ReportAgentToSupervisorPayload(
                status="error",
                error=str(e),
            ),
        }

    # ── Pass to DOCX generator ────────────────────────────────────────────────
    report_content = ReportContent(
        title               = report_sections.title,
        executive_summary   = report_sections.executive_summary,
        objective           = report_sections.objective,
        data_used           = report_sections.data_used,
        method              = report_sections.method,
        key_findings        = report_sections.key_findings,
        detailed_results    = report_sections.detailed_results,
        chart_paths         = chart_paths,
        interpretation      = report_sections.interpretation,
        important_observations = report_sections.important_observations,
        conclusion          = report_sections.conclusion,
    )

    docx_result = generate_docx(report_content)

    # ── Append result to whiteboard facts ────────────────────────────────────
    facts = list(wb_dict.get("established_facts") or [])

    if docx_result.status == "success":
        fact = (
            f"[Report Artifact] Report '{docx_result.title}' generated successfully. "
            f"ID: {docx_result.artifact_id}. Path: {docx_result.artifact_path}"
        )
    else:
        fact = f"[ReportAgent Error] Report generation failed: {docx_result.error}"

    facts.append(fact)
    wb_dict["established_facts"] = facts

    # ── Build return payload ──────────────────────────────────────────────────
    return_payload = ReportAgentToSupervisorPayload(
        status       = docx_result.status,
        artifact_type= "docx",
        artifact_id  = docx_result.artifact_id,
        title        = docx_result.title,
        artifact_path= docx_result.artifact_path,
        error        = docx_result.error,
    )

    return {
        "whiteboard":  WhiteboardState(**wb_dict),
        "action_type": "supervisor_loop",
        "payload":     return_payload,
    }
