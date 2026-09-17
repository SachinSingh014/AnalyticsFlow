from typing import TypedDict, Optional, Any

class AgentState(TypedDict):
    """
    The core state object passed between nodes in the LangGraph workflow.
    """
    # The user's input
    user_original_prompt: str
    
    # The routing decision made by the Interaction Agent
    action_type: Optional[str]
    
    # The extracted JSON payload (either analytical or rejection)
    payload: Optional[Any]
    
    # The final string output to be presented to the user
    final_response: Optional[str]
