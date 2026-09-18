"""
src/agents/validation.py

Placeholder for the Validation Agent.
Will be replaced with actual LLM-based grading logic in a future iteration.
"""
from src.schemas.state_models import AgentState
from src.core.middleware import capture_event

@capture_event(agent_name="ValidationAgent", action_type="AGENT_THINKING")
def validation_node(state: AgentState) -> AgentState:
    """
    Placeholder: Validation Agent.
    Automatically passes the draft back to the Supervisor for final formatting.
    """
    payload = state.get("payload")
    draft = getattr(payload, "draft_answer", "No draft provided.") if payload else "No draft provided."
    facts = getattr(payload, "established_facts", []) if payload else []

    # In production: grade the draft against data quality rules and return pass/fail + score.
    # For now: auto-pass everything.
    mock_validation = f"[PLACEHOLDER] Validation Agent auto-passed draft: '{draft[:80]}...'"

    from src.schemas.state_models import WhiteboardState
    whiteboard: WhiteboardState = state.get("whiteboard") or WhiteboardState()
    wb_dict = whiteboard.model_dump()
    wb_dict["status"] = "planning"

    return {
        "whiteboard": WhiteboardState(**wb_dict),
        "action_type": "supervisor_loop",  # Return to Supervisor to finalize
        "payload": payload,
    }
