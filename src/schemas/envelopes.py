from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Any, Dict

# ---------------------------------------------------------
# Interaction Agent Envelopes
# ---------------------------------------------------------

class InteractionToSupervisorPayload(BaseModel):
    user_original_prompt: str = Field(description="The user's original message.")
    extracted_goal: str = Field(description="The strict analytical goal extracted from the prompt.")
    detected_constraints: List[str] = Field(description="Any specific constraints, formatting rules, or filters.")
    dataset_references: List[str] = Field(
        default_factory=list,
        description="Exact resolved filenames (e.g. 'ai_hackathon_metrics.csv') mapped from the user's fuzzy mention. Populated by the Interaction Agent via the dataset registry."
    )
    extracted_concepts: List[str] = Field(
        default_factory=list,
        description="A list of nouns, dataset aliases, or column names mentioned by the user (e.g., ['sales rep', 'revenue', 'hackathon data']). Used by the Context Hydrator for semantic resolution."
    )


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


# ---------------------------------------------------------
# Supervisor → Sub-Agent Delegation Envelopes
# ---------------------------------------------------------

class SupervisorToCodeExecutorPayload(BaseModel):
    """Supervisor delegates a Pandas/DuckDB computation task to the Code Executor."""
    analytical_goal: str = Field(description="The specific sub-task to compute (e.g., 'calculate average salary by department').")
    dataset_references: List[str] = Field(description="List of dataset filenames/IDs relevant to this task.")
    required_columns: List[str] = Field(description="The specific columns needed for this operation.")
    filters: Dict[str, Any] = Field(default_factory=dict, description="Any filters to apply before computation.")
    whiteboard_context: Optional[str] = Field(default=None, description="Read-only JSON whiteboard snapshot injected as context.")


class CodeExecutorToSupervisorPayload(BaseModel):
    """Typed return envelope from the Code Executor back to the Supervisor."""
    analytical_goal: str = Field(description="The task that was executed.")
    status: Literal["success", "failure"] = Field(description="Whether execution produced a usable result.")
    result_summary: str = Field(description="The captured stdout result or error description.")
    chart_paths: List[str] = Field(default_factory=list, description="Absolute paths to any charts saved during execution.")
    error_details: Optional[str] = Field(default=None, description="Final error/traceback if status is 'failure'.")


class SupervisorToValidatorPayload(BaseModel):
    """Supervisor sends a draft answer to the Validation Agent for grading."""
    analytical_goal: str = Field(description="The original goal the answer is attempting to solve.")
    established_facts: List[str] = Field(description="The hard numbers / facts produced by the Code Executor.")
    draft_answer: str = Field(description="The Supervisor's draft synthesis of the answer.")

class SupervisorToFormatterPayload(BaseModel):
    """Supervisor passes validated facts to the Response Formatter for final rendering."""
    analytical_goal: str = Field(description="The analytical goal that has been completed.")
    validated_facts: List[str] = Field(description="The verified facts/numbers to present to the user.")
    chart_paths: Optional[List[str]] = Field(default=None, description="Paths to any generated chart images.")
    output_format_hint: Optional[str] = Field(default=None, description="Any formatting hints (e.g., 'use a table').")


class SupervisorToChartToolPayload(BaseModel):
    """Supervisor delegates chart generation to the Generate Chart Tool.
    The Supervisor MUST extract the exact numbers from established_facts before populating this.
    The tool itself does NOT access the whiteboard or perform analysis.
    """
    chart_type: Literal["bar", "line", "scatter", "pie", "histogram", "area"] = Field(
        description="The chart type chosen by the Supervisor. Must be one of the supported types."
    )
    data: List[Dict[str, Any]] = Field(
        description=(
            "Structured list of dicts containing the exact numbers to visualize. "
            "Example: [{\"sales_rep\": \"Alice\", \"revenue\": 49968.99}, ...]. "
            "The Supervisor must parse these from established_facts."
        )
    )
    x_axis: str = Field(description="The dict key to use as the X axis (categories/labels).")
    y_axis: Optional[str] = Field(
        default=None,
        description="The dict key to use as the Y axis (values). Not required for histogram."
    )
    title: str = Field(description="Descriptive chart title chosen by the Supervisor.")


class ChartToolToSupervisorPayload(BaseModel):
    """Structured result returned from the Generate Chart Tool back to the Supervisor."""
    status: Literal["success", "error"] = Field(description="Whether the chart was generated successfully.")
    chart_id: Optional[str] = Field(default=None, description="Unique ID of the chart artifact.")
    chart_type: Optional[str] = Field(default=None, description="The chart type that was generated.")
    chart_path: Optional[str] = Field(default=None, description="Absolute filesystem path to the saved chart .png.")
    error: Optional[str] = Field(default=None, description="Error description if status is 'error'.")


class SupervisorToDataStrategistPayload(BaseModel):
    """Supervisor asks the Data Strategist to evaluate available datasets and recommend analyses."""
    user_goal: str = Field(description="The user's original analytical intent or question (may be broad or recommendation-seeking).")
    dataset_references: List[str] = Field(description="List of available dataset filenames/IDs the strategist should evaluate.")
    relevant_memory_context: Optional[str] = Field(
        default=None,
        description="Any relevant Global Memory snippet the Supervisor has chosen to share (e.g., previous analytical preferences). Omit if not applicable."
    )


# ---------------------------------------------------------
# Data Strategist → Supervisor Return Envelopes
# ---------------------------------------------------------

class RecommendedOperation(BaseModel):
    """A single analytical operation recommended by the Data Strategist."""
    operation: str = Field(description="A concise name for the analysis (e.g., 'Revenue by Region').")
    reason: str = Field(description="Why this operation is appropriate given the available data.")
    priority: Literal["high", "medium", "low"] = Field(description="Relative importance of this operation.")
    required_data: List[str] = Field(description="Column names or data fields this operation depends on.")


class DatasetAssessment(BaseModel):
    """A brief summary of the dataset's type and content."""
    type: str = Field(description="Dataset type, e.g., 'structured_tabular' or 'unstructured_document'")
    summary: str = Field(description="One sentence describing the overall dataset content.")


class DataStrategistToSupervisorPayload(BaseModel):
    """The structured strategy report returned from the Data Strategist to the Supervisor."""
    dataset_assessment: DatasetAssessment = Field(
        description="Overall summary of the dataset(s) being evaluated."
    )
    recommended_operations: List[RecommendedOperation] = Field(
        description="Ordered list of recommended analytical operations."
    )
    status: Literal["success", "insufficient_information"] = Field(
        description="Whether the strategist found meaningful operations to recommend."
    )
    reason: Optional[str] = Field(
        default=None,
        description="Explanation if status is 'insufficient_information'."
    )


# ---------------------------------------------------------
# Supervisor Decision Schema
# The LLM must choose ONE action per reasoning turn.
# This enforces a single, deterministic decision at each step.
# ---------------------------------------------------------

class WhiteboardUpdate(BaseModel):
    """Used when the Supervisor needs to update the analytical state before delegating."""
    field: Literal["current_goal", "active_datasets", "applied_filters", "established_facts", "current_blockers", "status"] = Field(
        description="The specific whiteboard slot to overwrite."
    )
    value: Any = Field(description="The new value to write into that slot.")

class SupervisorDecision(BaseModel):
    """
    The strictly typed output of the Supervisor's reasoning turn.
    The LLM must choose exactly ONE action per invocation.
    """
    reasoning: str = Field(
        description="A brief internal monologue (1-3 sentences) explaining the decision."
    )
    action: Literal[
        "update_whiteboard",
        "delegate_to_code_executor",
        "delegate_to_data_strategist",
        "delegate_to_chart_tool",
        "delegate_to_validator",
        "delegate_to_formatter",
        "task_complete"
    ] = Field(
        description="The single action to take this turn."
    )
    whiteboard_update: Optional[WhiteboardUpdate] = Field(
        default=None,
        description="Populate ONLY if action is 'update_whiteboard'."
    )
    code_executor_payload: Optional[SupervisorToCodeExecutorPayload] = Field(
        default=None,
        description="Populate ONLY if action is 'delegate_to_code_executor'."
    )
    data_strategist_payload: Optional[SupervisorToDataStrategistPayload] = Field(
        default=None,
        description="Populate ONLY if action is 'delegate_to_data_strategist'."
    )
    chart_tool_payload: Optional[SupervisorToChartToolPayload] = Field(
        default=None,
        description="Populate ONLY if action is 'delegate_to_chart_tool'. Must contain exact numbers extracted from established_facts."
    )
    validator_payload: Optional[SupervisorToValidatorPayload] = Field(
        default=None,
        description="Populate ONLY if action is 'delegate_to_validator'."
    )
    formatter_payload: Optional[SupervisorToFormatterPayload] = Field(
        default=None,
        description="Populate ONLY if action is 'delegate_to_formatter'."
    )
