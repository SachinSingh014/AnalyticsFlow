from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Any, Dict

# ---------------------------------------------------------
# Memory Manager Envelopes
# ---------------------------------------------------------

class SupervisorToMemoryManagerPayload(BaseModel):
    """Supervisor sends a candidate instruction to the Memory Manager for evaluation.
    The Memory Manager is the sole arbiter of what enters Global Memory.
    """
    candidate_instruction: str = Field(
        description=(
            "The raw user instruction or agent-observed preference that is a potential "
            "long-term memory candidate. Example: 'From now on, always use bar charts.'"
        )
    )
    source_context: Optional[str] = Field(
        default=None,
        description="Brief context explaining where this candidate came from (e.g. 'User said during session sess_abc')."
    )


class MemoryRecord(BaseModel):
    """The structured output that the Memory Manager LLM must produce.
    Maps the candidate instruction to the exact Global Memory schema.
    The LLM must classify, key, and value the memory correctly.
    """
    decision: Literal["accept", "reject"] = Field(
        description=(
            "'accept' if the instruction is a genuine, persistent, long-term preference or fact. "
            "'reject' if it is a one-time instruction, too vague, or not about the user."
        )
    )
    rejection_reason: Optional[str] = Field(
        default=None,
        description="Required if decision is 'reject'. Explain why this is not worth storing."
    )
    category: Optional[Literal[
        "demographic",
        "formatting_preference",
        "analytical_constraint",
        "domain_knowledge"
    ]] = Field(
        default=None,
        description=(
            "Required if decision is 'accept'. The memory category:\n"
            "  'demographic'          — user name, role, organisation.\n"
            "  'formatting_preference'— chart style, output format, language, layout.\n"
            "  'analytical_constraint'— rules about how analysis should be performed (e.g. 'always use Pandas first').\n"
            "  'domain_knowledge'     — user's technical domain, tools, or industry expertise."
        )
    )
    memory_key: Optional[str] = Field(
        default=None,
        description=(
            "Required if decision is 'accept'. "
            "A short, snake_case unique identifier for this fact (e.g. 'chart_style', 'user_name', "
            "'code_execution_rules'). This key is the natural primary key — writing the same key "
            "again OVERWRITES the old value, preventing duplicate bloat."
        )
    )
    memory_value: Optional[str] = Field(
        default=None,
        description=(
            "Required if decision is 'accept'. "
            "The concise, canonical statement of the rule or fact to store. "
            "Preserve the user's exact intent but normalise phrasing. "
            "Example: 'Always use high-contrast bar charts. Dislikes pie charts.'"
        )
    )


class MemoryManagerToSupervisorPayload(BaseModel):
    """Result returned from the Memory Manager back to the Supervisor."""
    decision: Literal["accepted", "rejected"] = Field(
        description="Whether the candidate was written to Global Memory."
    )
    action: Optional[Literal["created", "updated", "rejected"]] = Field(
        default=None,
        description="DB action taken: 'created' (new key), 'updated' (existing key overwritten), or 'rejected'."
    )
    category: Optional[str] = Field(default=None)
    memory_key: Optional[str] = Field(default=None)
    memory_value: Optional[str] = Field(default=None)
    reason: Optional[str] = Field(
        default=None,
        description="Populated if decision is 'rejected', explaining why."
    )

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


class SupervisorToReportAgentPayload(BaseModel):
    """Supervisor delegates report creation to the Report Agent.
    The Supervisor must supply all verified facts. The Report Agent
    does NOT perform analysis or access the whiteboard directly.
    """
    analytical_goal: str = Field(
        description="The original analytical goal that has been fully completed and validated."
    )
    validated_facts: List[str] = Field(
        description="The complete list of verified facts/numbers from established_facts on the whiteboard."
    )
    chart_paths: List[str] = Field(
        default_factory=list,
        description="Absolute paths to any .png chart artifacts generated by the Chart Tool."
    )
    dataset_names: List[str] = Field(
        default_factory=list,
        description="Names of the datasets that were analyzed (e.g. 'q3_sales.xlsx')."
    )
    report_format_instructions: Optional[str] = Field(
        default=None,
        description="Any user-specified report format instructions (e.g. 'management style', 'brief')."
    )
    relevant_memory_context: Optional[str] = Field(
        default=None,
        description="Relevant Global Memory snippet about user report preferences. Filtered by Supervisor."
    )


class ReportSection(BaseModel):
    """Pydantic model that forces the Report Agent LLM to produce all 11 sections.
    This is the structured output schema; the LLM must fill every field.
    """
    title: str = Field(
        description="Formal title of the report (e.g. 'Sales Analysis Report — Q3 2024')."
    )
    executive_summary: str = Field(
        description=(
            "High-level, non-technical overview of the most critical takeaways. "
            "Written so management can understand the result instantly. 2-4 sentences."
        )
    )
    objective: str = Field(
        description="A brief statement defining the original analytical goal. 1-2 sentences."
    )
    data_used: str = Field(
        description="Summary of the datasets that were analyzed (names, scope, time period if known)."
    )
    method: str = Field(
        description=(
            "Plain-English explanation of how the data was evaluated. "
            "Translate technical terms into accessible language. "
            "NEVER alter the underlying conclusion."
        )
    )
    key_findings: List[str] = Field(
        description=(
            "Structured bulleted list of primary discoveries extracted STRICTLY from validated facts. "
            "FORBIDDEN: inventing findings not present in the validated data. "
            "Example: 'William Gould generated the highest revenue at $49,969.'"
        )
    )
    detailed_results: str = Field(
        description=(
            "Deep dive into specific metrics, numerical values, and comparisons from the validated facts. "
            "Preserve all exact numbers. Do not round unless already rounded in the source facts."
        )
    )
    interpretation: str = Field(
        description=(
            "Contextualize the findings. "
            "FORBIDDEN: inventing business reasons for trends unless the analytical results explicitly proved them."
        )
    )
    important_observations: str = Field(
        description="Significant qualifications, anomalies, data gaps, or limitations found in the analysis."
    )
    conclusion: str = Field(
        description="Final summarizing statement wrapping up the report. 2-3 sentences."
    )


class ReportAgentToSupervisorPayload(BaseModel):
    """Structured result returned from the Report Agent back to the Supervisor."""
    status: Literal["success", "error"] = Field(description="Whether the report was generated.")
    artifact_type: str = Field(default="docx", description="File type of the generated artifact.")
    artifact_id: Optional[str] = Field(default=None, description="Unique report ID.")
    title: Optional[str] = Field(default=None, description="Title of the generated report.")
    artifact_path: Optional[str] = Field(default=None, description="Absolute path to the .docx file.")
    error: Optional[str] = Field(default=None, description="Error description if status is 'error'.")


# ---------------------------------------------------------
# Semantic Retriever Envelopes
# ---------------------------------------------------------

class SupervisorToSemanticRetrieverPayload(BaseModel):
    """Supervisor delegates a qualitative text retrieval task to the Semantic Retriever.
    The Retriever is the sole agent that queries the RAG (Qdrant) system.
    Context is strictly sandboxed: only the search goal and dataset_id are provided.
    """
    analytical_goal: str = Field(
        description="The qualitative question to answer from unstructured text (e.g., 'What are the main themes in the document?')."
    )
    dataset_id: str = Field(
        description="The exact dataset_id (e.g., 'dataset_d00426b3') to scope the Qdrant search. The Retriever MUST NOT search outside this scope."
    )
    dataset_filename: str = Field(
        description="Human-readable filename for citation purposes (e.g., 'system_design_doc.pdf')."
    )
    top_k: int = Field(
        default=5,
        description="Number of top chunks to retrieve from the vector store per query. Default is 5."
    )


class EvidenceItem(BaseModel):
    """A single piece of source evidence that supports a finding."""
    file: str = Field(description="Filename of the source document.")
    page_or_row: str = Field(description="Page number, sheet name, or row number where the evidence was found.")
    excerpt: str = Field(description="The exact text excerpt from the retrieved chunk.")


class SemanticFinding(BaseModel):
    """A single qualitative conclusion synthesized from retrieved evidence."""
    finding: str = Field(description="The synthesized qualitative conclusion.")
    evidence: List[EvidenceItem] = Field(description="The source chunks that support this finding.")


class SemanticRetrieverToSupervisorPayload(BaseModel):
    """Typed return envelope from the Semantic Retriever back to the Supervisor."""
    status: Literal["success", "no_relevant_evidence", "failure"] = Field(
        description="'success' if relevant chunks were found and synthesized. 'no_relevant_evidence' if retrieval returned nothing useful. 'failure' on system error."
    )
    analytical_goal: str = Field(description="The original qualitative goal that was attempted.")
    findings: List[SemanticFinding] = Field(
        default_factory=list,
        description="Structured list of qualitative findings, each grounded in specific evidence."
    )
    retrieval_metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional metadata about the retrieval run (e.g., chunks_retrieved, queries_used)."
    )
    error_details: Optional[str] = Field(
        default=None,
        description="Error description if status is 'failure'."
    )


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
        "delegate_to_semantic_retriever",
        "delegate_to_chart_tool",
        "delegate_to_report_agent",
        "delegate_to_memory_manager",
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
    report_agent_payload: Optional[SupervisorToReportAgentPayload] = Field(
        default=None,
        description="Populate ONLY if action is 'delegate_to_report_agent'. Must supply all validated_facts and chart_paths."
    )
    memory_manager_payload: Optional[SupervisorToMemoryManagerPayload] = Field(
        default=None,
        description="Populate ONLY if action is 'delegate_to_memory_manager'. Supply the raw candidate instruction verbatim from the user."
    )
    semantic_retriever_payload: Optional[SupervisorToSemanticRetrieverPayload] = Field(
        default=None,
        description="Populate ONLY if action is 'delegate_to_semantic_retriever'. Provide the qualitative goal and the exact dataset_id to search within."
    )
    validator_payload: Optional[SupervisorToValidatorPayload] = Field(
        default=None,
        description="Populate ONLY if action is 'delegate_to_validator'."
    )
    formatter_payload: Optional[SupervisorToFormatterPayload] = Field(
        default=None,
        description="Populate ONLY if action is 'delegate_to_formatter'."
    )
