Here are the exact JSON schemas you should enforce for every major handoff in your V1 architecture.

### 1. Interaction Agent ➔ Supervisor
- **Trigger:** The user sends a new message.
- **Purpose:** The Interaction Agent cleans the prompt, drops conversational filler, extracts the strict analytical goal, and passes it to the orchestrator.

```json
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
```

### 2. Supervisor ➔ Code Executor (The Quant)
- **Trigger:** The Supervisor needs structured data math.
- **Purpose:** The Supervisor provides the specific analytical goal and the exact database schemas (Metadata). Notice that the Supervisor does not send the user's chat history.

```json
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
```

### 3. Code Executor ➔ Supervisor
- **Trigger:** The `execute_python` or `execute_sql` tool finishes running.
- **Purpose:** The Code Executor returns the hard math to the Supervisor. If the code failed, it returns the error string here so the Supervisor can tell it to try again.

```json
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
```

### 4. Supervisor ➔ Semantic Retriever (The Qualitative Analyst)
- **Trigger:** The Supervisor needs to query unstructured text (Word/PDF).
- **Purpose:** The Supervisor converts a broad user question into a targeted semantic search query.

```json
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
```

### 5. Semantic Retriever ➔ Supervisor
- **Trigger:** RAG finishes searching and reading chunks.
- **Purpose:** The Semantic Retriever returns synthesized facts and strict citations.

```json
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
```

### 6. Supervisor ➔ Validation Agent (The Judge)
- **Trigger:** The Supervisor finishes all tool calls and compiles a draft answer.
- **Purpose:** The Supervisor submits its work for grading. The payload includes the original rules so the Judge can be perfectly objective.

```json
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
```

### 7. Validation Agent ➔ Supervisor
- **Trigger:** The Judge finishes evaluating the draft.
- **Purpose:** Returns a strict pass/fail score. If it fails, the Supervisor reads the critique_reason and starts a new orchestration loop.

```json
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
```

### 8. Supervisor ➔ Response Formatter
- **Trigger:** The Validation Agent returns `{"pass": true}`.
- **Purpose:** The final handoff. The Supervisor sends the verified facts and charts to the presenter, stripping out all the messy execution history.

```json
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
```

### 9. Interaction Agent ➔ Response Formatter (Out-of-Domain)
- **Trigger:** The user asks a question that has absolutely nothing to do with analyzing Excel, CSV, Word, or PDF data.
- **Purpose:** Bypasses the Supervisor entirely. Sends a rejection flag to the Formatter so it can politely redirect the user, applying any Global Memory tone preferences.

```json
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
```

---

## Remaining Specialized Agents

Here are the strict JSON envelope contracts for the remaining specialized agents.

Notice how the Memory Manager breaks the standard pattern—because it operates asynchronously, it does not use direct agent-to-agent envelopes.

### 10. Supervisor ➔ Data Strategist
- **Trigger:** The user asks a vague question (e.g., "What can I do with this HR data?") and the Supervisor lacks a concrete analytical goal.
- **Purpose:** Passes the dataset structure to the Strategist to brainstorm relevant KPIs and queries.

```json
{
  "sender": "Supervisor",
  "receiver": "DataStrategist",
  "action_type": "request_analytical_strategy",
  "payload": {
    "user_original_prompt": "What interesting trends should I look for in this dataset?",
    "dataset_schemas": {
      "employees.xlsx": ["emp_id", "department", "salary", "hire_date", "remote_status"]
    },
    "industry_context": "Technology sector"
  }
}
```

### 11. Data Strategist ➔ Supervisor
- **Trigger:** The Data Strategist finishes brainstorming (potentially using its `web_search` tool for industry standards).
- **Purpose:** Returns a structured list of actionable operations the Supervisor can execute.

```json
{
  "sender": "DataStrategist",
  "receiver": "Supervisor",
  "action_type": "inform_analytical_strategy",
  "payload": {
    "status": "success",
    "recommended_goals": [
      {
        "goal": "Analyze salary parity across departments.",
        "required_columns": ["department", "salary"]
      },
      {
        "goal": "Determine remote work impact on retention.",
        "required_columns": ["remote_status", "hire_date"]
      }
    ]
  }
}
```

### 12. Supervisor ➔ Report Agent
- **Trigger:** The math is done, and the user explicitly requested a physical file export (e.g., "Generate a Word document like my sample").
- **Purpose:** Hands off the raw facts, generated charts, and the user's template to the document builder.

```json
{
  "sender": "Supervisor",
  "receiver": "ReportAgent",
  "action_type": "request_document_generation",
  "payload": {
    "validated_facts": ["Average IT salary is $120k", "Average HR salary is $90k"],
    "chart_paths": ["/charts/salary_comparison_bar.png"],
    "sample_template_id": "doc_Q2_sample_format.docx",
    "export_format": "docx"
  }
}
```

### 13. Report Agent ➔ Supervisor
- **Trigger:** The Report Agent successfully uses the `create_report` tool on the backend.
- **Purpose:** Returns the path of the newly created file so the Supervisor can pass it down the chain to the Response Formatter.

```json
{
  "sender": "ReportAgent",
  "receiver": "Supervisor",
  "action_type": "inform_document_generation",
  "payload": {
    "status": "success",
    "generated_file_path": "/exports/Q3_Analysis_Final.docx",
    "error_message": null
  }
}
```

---

## The Memory Manager Exception (No Direct Envelopes)
In your architecture, the Supervisor never directly messages the Memory Manager, and the Memory Manager never directly messages the Supervisor.

If the Supervisor had to pause its orchestration loop to talk to the Memory Manager, the user would experience severe latency. Instead, they communicate strictly through the backend database.

### How Information Reaches the Memory Manager (The Background Queue):
Instead of a JSON envelope from an agent, your Python backend automatically ships the final Trace Log to the Memory Manager's queue after the user's request is complete. The Memory Manager reads the log and uses its `update_global_memory` tool to write to the database.

### How Information Reaches the Supervisor (Context Injection):
The Memory Manager does not send a JSON message to wake up the Supervisor. Instead, the next time the user sends a message, your Python backend queries the Global Memory database and automatically injects it into the Supervisor's prompt payload.

```json
{
  "sender": "System_Backend",
  "receiver": "Supervisor",
  "action_type": "initialize_orchestration",
  "payload": {
    "user_original_prompt": "Make me a chart of the salaries.",
    "global_memory_injected": {
      "user_role": "CFO",
      "chart_preference": "Bar charts only, never pie charts",
      "formatting": "Strictly professional"
    }
  }
}
```