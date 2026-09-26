"""
src/agents/chart_node.py

LangGraph node that wraps the Generate Chart Tool.

This node is NOT an LLM agent. It is a thin deterministic wrapper that:
  1. Extracts the SupervisorToChartToolPayload from state.
  2. Calls the generate_chart() tool with the Supervisor-provided parameters.
  3. Appends the chart result path to whiteboard.established_facts.
  4. Returns action_type = 'supervisor_loop' so the Supervisor decides next steps.

The Supervisor is solely responsible for:
  - Extracting numbers from established_facts
  - Deciding chart type, x_axis, y_axis, and title
  - Building the SupervisorToChartToolPayload

This node does NOT:
  - Query the dataset
  - Access Global Memory
  - Make any analytical decisions
"""

from src.schemas.state_models import AgentState, WhiteboardState
from src.schemas.envelopes import SupervisorToChartToolPayload, ChartToolToSupervisorPayload
from src.tools.visualization.chart_generator import generate_chart
from src.core.middleware import capture_event


@capture_event(agent_name="ChartTool", action_type="TOOL_CALL")
def chart_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Generate Chart Tool.

    Receives SupervisorToChartToolPayload, calls generate_chart(),
    and appends the result to established_facts.
    Always returns supervisor_loop so the Supervisor decides the next action.
    """
    payload    = state.get("payload")
    whiteboard: WhiteboardState = state.get("whiteboard") or WhiteboardState()
    wb_dict    = whiteboard.model_dump()

    # ── Unpack the payload ────────────────────────────────────────────────────
    if isinstance(payload, SupervisorToChartToolPayload):
        chart_type = payload.chart_type
        data       = payload.data
        x_axis     = payload.x_axis
        y_axis     = payload.y_axis
        title      = payload.title
    elif isinstance(payload, dict) and "chart_type" in payload:
        # LangGraph may serialize Pydantic models to dicts between nodes
        chart_type = payload["chart_type"]
        data       = payload["data"]
        x_axis     = payload["x_axis"]
        y_axis     = payload.get("y_axis")
        title      = payload["title"]
    else:
        # Invalid payload — report error back to Supervisor
        error_fact = "[ChartTool] Error: received an invalid payload. Supervisor must provide SupervisorToChartToolPayload."
        facts = list(wb_dict.get("established_facts") or [])
        facts.append(error_fact)
        wb_dict["established_facts"] = facts
        return {
            "whiteboard":  WhiteboardState(**wb_dict),
            "action_type": "supervisor_loop",
            "payload": ChartToolToSupervisorPayload(
                status="error",
                error="Invalid chart payload received.",
            ),
        }

    # ── Call the deterministic chart tool ────────────────────────────────────
    result = generate_chart(
        chart_type=chart_type,
        data=data,
        x_axis=x_axis,
        y_axis=y_axis,
        title=title,
    )

    # ── Append result to whiteboard facts ────────────────────────────────────
    facts = list(wb_dict.get("established_facts") or [])

    if result.status == "success":
        fact = (
            f"[Chart Artifact] {result.chart_type.upper()} chart '{title}' "
            f"generated successfully. Path: {result.chart_path}"
        )
    else:
        fact = f"[ChartTool Error] Chart generation failed: {result.error}"

    facts.append(fact)
    wb_dict["established_facts"] = facts

    # ── Build typed return payload for Supervisor ─────────────────────────────
    return_payload = ChartToolToSupervisorPayload(
        status=result.status,
        chart_id=result.chart_id,
        chart_type=result.chart_type,
        chart_path=result.chart_path,
        error=result.error,
    )

    return {
        "whiteboard":  WhiteboardState(**wb_dict),
        "action_type": "supervisor_loop",
        "payload":     return_payload,
    }
