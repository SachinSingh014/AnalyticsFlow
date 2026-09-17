from pydantic import BaseModel, Field
from typing import List, Literal, Optional

# ---------------------------------------------------------
# Interaction Agent Envelopes
# ---------------------------------------------------------

class InteractionToSupervisorPayload(BaseModel):
    user_original_prompt: str = Field(description="The user's original message.")
    extracted_goal: str = Field(description="The strict analytical goal extracted from the prompt.")
    detected_constraints: List[str] = Field(description="Any specific constraints, formatting rules, or filters.")

class InteractionToFormatterPayload(BaseModel):
    user_original_prompt: str = Field(description="The user's original message.")
    rejection_category: str = Field(description="Category of the rejection, e.g., 'creative_writing', 'general_chat'.")
    rejection_reason: str = Field(description="Explanation of why this system cannot handle the request.")
    suggested_redirect: str = Field(description="A suggestion on what the user should ask instead (data analytics).")

# The Interaction Agent's structured output choice
class InteractionClassification(BaseModel):
    action_type: Literal["execute_analytical_goal", "reject_out_of_domain"] = Field(
        description="Must be 'execute_analytical_goal' for data analysis tasks, or 'reject_out_of_domain' for unrelated questions."
    )
    analytical_payload: Optional[InteractionToSupervisorPayload] = Field(
        default=None, 
        description="Populate this if action_type is 'execute_analytical_goal'."
    )
    rejection_payload: Optional[InteractionToFormatterPayload] = Field(
        default=None, 
        description="Populate this if action_type is 'reject_out_of_domain'."
    )
