from src.schemas.state_models import AgentState

def supervisor_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Supervisor Agent (Placeholder).
    """
    # For now, simply return a hardcoded response indicating it's under construction.
    return {
        "final_response": "Supervisor not available yet. (Data Analysis pipeline under construction)"
    }
