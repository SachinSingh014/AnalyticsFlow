Here are the exact JSON schemas you should enforce for every major handoff in your V1 architecture.

1. Interaction Agent ➔ Supervisor
Trigger: The user sends a new message.
Purpose: The Interaction Agent cleans the prompt, drops conversational filler, extracts the strict analytical goal, and passes it to the orchestrator.

JSON
{
  "sender": "InteractionAgent",
  "receiver": "Supervisor",
  "action_type": "execute_analytical_goal",
  "payload": {
    "user_original_prompt": "Hey! Can you look at the sales excel and tell me the Q3 total? Also a bar chart would be great.",
    "extracted_goal": "Calculate total revenue for Q3 and generate a bar chart.",
    "detected_constraints": ["Target metric: Total Revenue", "Timeframe: Q3", "Output requirement: Bar chart"]
  }
}
2. Supervisor ➔ Code Executor (The Quant)
Trigger: The Supervisor needs structured data math.
Purpose: The Supervisor provides the specific analytical goal and the exact database schemas (Metadata). Notice that the Supervisor does not send the user's chat history.

JSON
{
  "sender": "Supervisor",
  "receiver": "CodeExecutor",
  "action_type": "request_code_execution",
  "payload": {
    "analytical_goal": "Group by region and sum the revenue column for Q3.",
    "active_filters": {"quarter": "Q3"},
    "dataset_schemas": {
      "sales_data.xlsx": ["transaction_id (int)", "region (str)", "revenue (float)", "quarter (str)"]
    }
  }
}
3. Code Executor ➔ Supervisor
Trigger: The execute_python or execute_sql tool finishes running.
Purpose: The Code Executor returns the hard math to the Supervisor. If the code failed, it returns the error string here so the Supervisor can tell it to try again.

JSON
{
  "sender": "CodeExecutor",
  "receiver": "Supervisor",
  "action_type": "inform_execution_result",
  "payload": {
    "status": "success",
    "result_type": "aggregated_data",
    "data": [
      {"region": "North America", "total_revenue": 1500000}, 
      {"region": "EMEA", "total_revenue": 950000}
    ],
    "error_message": null
  }
}
4. Supervisor ➔ Semantic Retriever (The Qualitative Analyst)
Trigger: The Supervisor needs to query unstructured text (Word/PDF).
Purpose: The Supervisor converts a broad user question into a targeted semantic search query.

JSON
{
  "sender": "Supervisor",
  "receiver": "SemanticRetriever",
  "action_type": "request_knowledge_retrieval",
  "payload": {
    "search_query": "Remote work policy requirements for regional managers",
    "target_document_ids": ["doc_HR_policy_2026.pdf"],
    "required_detail_level": "high"
  }
}
5. Semantic Retriever ➔ Supervisor
Trigger: RAG finishes searching and reading chunks.
Purpose: The Semantic Retriever returns synthesized facts and strict citations.

JSON
{
  "sender": "SemanticRetriever",
  "receiver": "Supervisor",
  "action_type": "inform_retrieval_result",
  "payload": {
    "status": "success",
    "extracted_facts": [
      "Regional managers are permitted up to 3 remote days per week.",
      "Fully remote work requires VP approval."
    ],
    "citations": ["doc_HR_policy_2026.pdf, page 14, section 3.1"]
  }
}
6. Supervisor ➔ Validation Agent (The Judge)
Trigger: The Supervisor finishes all tool calls and compiles a draft answer.
Purpose: The Supervisor submits its work for grading. The payload includes the original rules so the Judge can be perfectly objective.

JSON
{
  "sender": "Supervisor",
  "receiver": "ValidationAgent",
  "action_type": "request_validation",
  "payload": {
    "user_original_prompt": "Calculate Q3 revenue and give me a bar chart.",
    "global_memory_rules": {"formatting": "Use bullet points for metrics."},
    "draft_answer_data": "North America hit $1.5M, EMEA hit $950K.",
    "generated_artifacts": ["/charts/q3_revenue_bar.png"]
  }
}
7. Validation Agent ➔ Supervisor
Trigger: The Judge finishes evaluating the draft.
Purpose: Returns a strict pass/fail score. If it fails, the Supervisor reads the critique_reason and starts a new orchestration loop.

JSON
{
  "sender": "ValidationAgent",
  "receiver": "Supervisor",
  "action_type": "inform_validation_score",
  "payload": {
    "pass": false,
    "score": 60,
    "critique_reason": "You successfully generated the chart and math, but you failed to format the metrics as bullet points per the user's global memory rules.",
    "missing_elements": ["bullet point formatting"]
  }
}
8. Supervisor ➔ Response Formatter
Trigger: The Validation Agent returns {"pass": true}.
Purpose: The final handoff. The Supervisor sends the verified facts and charts to the presenter, stripping out all the messy execution history.

JSON
{
  "sender": "Supervisor",
  "receiver": "ResponseFormatter",
  "action_type": "render_final_response",
  "payload": {
    "validated_facts": [
      "Q3 North America Revenue: $1,500,000",
      "Q3 EMEA Revenue: $950,000"
    ],
    "artifacts": ["/charts/q3_revenue_bar.png"],
    "global_memory_tone": "Professional and concise",
    "recent_chat_context": "User previously asked about Q2, now comparing to Q3."
  }
}

9. Interaction Agent ➔ Response Formatter (Out-of-Domain)
Trigger: The user asks a question that has absolutely nothing to do with analyzing Excel, CSV, Word, or PDF data.
Purpose: Bypasses the Supervisor entirely. Sends a rejection flag to the Formatter so it can politely redirect the user, applying any Global Memory tone preferences.

JSON
{
  "sender": "InteractionAgent",
  "receiver": "ResponseFormatter",
  "action_type": "reject_out_of_domain",
  "payload": {
    "user_original_prompt": "Write me a poem about the ocean.",
    "rejection_category": "creative_writing",
    "rejection_reason": "User requested creative writing. This system is strictly limited to data analytics and document retrieval.",
    "suggested_redirect": "Offer to analyze a dataset or search a document instead."
  }
}