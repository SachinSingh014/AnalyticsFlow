"""
src/agents/code_executor.py

Placeholder for the Code Executor Agent.
Will be replaced with actual Pandas/DuckDB sandbox execution in a future iteration.
"""
from src.schemas.state_models import AgentState
from src.core.middleware import capture_event

@capture_event(agent_name="CodeExecutor", action_type="TOOL_CALL")
def code_executor_node(state: AgentState) -> AgentState:
    """
    Placeholder: Code Executor Agent.
    Returns a mock result so the Supervisor can continue the loop.
    """
    payload = state.get("payload")
    goal = getattr(payload, "analytical_goal", "Unknown task") if payload else "Unknown task"

    # Mock result - in production this runs Pandas/DuckDB
    mock_result = f"[PLACEHOLDER] Code Executor received task: '{goal}'. No real computation yet."

    # Return result back to Supervisor for evaluation
    from src.schemas.state_models import WhiteboardState
    whiteboard: WhiteboardState = state.get("whiteboard") or WhiteboardState()
    wb_dict = whiteboard.model_dump()
    wb_dict["established_facts"] = wb_dict.get("established_facts", []) + [mock_result]
    wb_dict["status"] = "planning"

    return {
        "whiteboard": WhiteboardState(**wb_dict),
        "action_type": "supervisor_loop",  # Return to Supervisor to evaluate
        "payload": state.get("payload"),
    }
