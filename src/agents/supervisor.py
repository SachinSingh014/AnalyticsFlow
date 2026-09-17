from src.schemas.state_models import AgentState
from src.core.middleware import capture_event

@capture_event(agent_name="Supervisor", action_type="AGENT_THINKING")
def supervisor_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Supervisor Agent (Placeholder).
    """
    # For now, simply return a hardcoded response indicating it's under construction.
    return {
        "final_response": "Supervisor not available yet. (Data Analysis pipeline under construction)"
    }
