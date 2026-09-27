from typing import TypedDict, Optional, Any, List, Dict
from pydantic import BaseModel, Field

# ---------------------------------------------------------
# The JSON Whiteboard (Analytical State)
# Strictly typed fixed-slot schema.
# The Supervisor is the SOLE editor. Sub-agents get it as read-only context.
# ---------------------------------------------------------

class WhiteboardState(BaseModel):
    """
    The Analytical State Whiteboard — a strictly typed JSON object.
    Fixed slots prevent bloat. Agents overwrite, never append freely.
    """
    current_goal: Optional[str] = Field(
        default=None,
        description="The overarching objective of the current analysis loop (max 1 sentence)."
    )
    active_datasets: List[str] = Field(
        default_factory=list,
        description="List of dataset IDs or filenames currently being queried."
    )
    applied_filters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Any strict filters or assumptions currently applied to the data."
    )
    established_facts: List[str] = Field(
        default_factory=list,
        description="Hard facts or numbers calculated in previous steps. Overwritten, not infinitely appended."
    )
    current_blockers: Optional[str] = Field(
        default=None,
        description="Errors or missing data preventing execution. Null if clear."
    )
    status: str = Field(
        default="planning",
        description="Current phase of the orchestration loop.",
        # Enum: planning | executing_code | searching_text | synthesizing | complete
    )
    active_dataset_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Cache of loaded metadata objects keyed by filename. "
            "Populated by the Supervisor on first encounter. Prevents repeated DB reads."
        )
    )


# ---------------------------------------------------------
# LangGraph Agent State
# The single state dictionary flowing through all graph nodes.
# ---------------------------------------------------------

class AgentState(TypedDict):
    """
    The core state object passed between nodes in the LangGraph workflow.
    """
    # Unique identifier for this chat session (used to key Redis state)
    session_id: str

    # Unique identifier for the user (used for MongoDB Global Memory)
    user_id: str

    # The user's original input
    user_original_prompt: str

    # Routing decision from the Interaction Agent or Supervisor
    action_type: Optional[str]

    # The active JSON payload being passed between agents
    payload: Optional[Any]

    # The JSON Whiteboard — owned exclusively by the Supervisor
    whiteboard: Optional[WhiteboardState]

    # Final string output to be presented to the user
    final_response: Optional[str]
