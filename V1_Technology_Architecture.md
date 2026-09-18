# V1 Technology Architecture

## Production-Grade Data Analyst Multi-Agent System

**Status:** V1 Implementation Baseline  
**Deployment:** Locally installed application  
**Architecture:** Modular monolith with clear component boundaries

---

## 1. Purpose

This document defines the technology architecture for V1 of the Data Analyst Multi-Agent System.

The system is a specialized AI data-analysis application that accepts Excel, Word, and PDF data, understands analytical requests, orchestrates specialized agents, performs deterministic computation, retrieves information from unstructured documents, validates results, and returns user-facing answers and optional artifacts such as charts and reports.

The core stack is:

- **Frontend:** React
- **Backend:** Python
- **API:** FastAPI
- **Agent orchestration:** LangGraph
- **Contracts/validation:** Pydantic
- **Analytics:** DuckDB, Pandas, NumPy, SciPy, scikit-learn
- **Global Memory:** NoSQL
- **Runtime/cache:** Redis
- **Semantic retrieval:** Vector database
- **File/artifact storage:** Local storage abstraction in V1
- **LLMs:** Ollama and external API/cloud providers
- **External tools:** MCP
- **Streaming:** SSE or WebSocket
- **Reporting:** python-docx
- **Observability:** Structured logs and execution traces

The architecture intentionally avoids unnecessary microservices in V1. It should be implemented as a modular monolith so development, debugging, and local deployment remain manageable.

---

# 2. Core Architectural Principle

The system separates:

1. User interaction
2. Agent orchestration
3. Agent execution
4. Tool execution
5. Dataset management
6. Analytical computation
7. Semantic retrieval
8. Memory
9. Validation
10. Presentation

The central principle is:

> **The LLM decides what should happen; deterministic application code controls how it happens.**

For example:

```text
Supervisor Agent
      |
      | request analysis
      v
Code Executor
      |
      | tool_call
      v
Agent Runtime
      |
      | validate + authorize
      v
Python / DuckDB
      |
      | tool_response
      v
Code Executor
      |
      v
Supervisor
```

The LLM must not directly execute Python, access arbitrary files, or bypass tool authorization.

---

# 3. High-Level Architecture

```text
                         USER
                           |
                           v
                     React Frontend
                           |
                    HTTP / SSE / WS
                           |
                           v
                      FastAPI API
                           |
                           v
                 Python Application Layer
                           |
                 +---------+---------+
                 |                   |
                 v                   v
             LangGraph          Application Services
                 |              / Storage / Memory
                 v
             Supervisor
                 |
       +---------+----------+----------------+
       |         |          |                |
       v         v          v                v
 Interaction  Strategist  Quant          Retriever
 Agent        Agent       Agent            Agent
                           |                |
                           v                v
                         Tools            RAG
                           |
              +------------+-------------+
              |            |             |
              v            v             v
           DuckDB       Python       Vector DB
                        Sandbox
```

Supporting infrastructure:

```text
NoSQL       -> persistent Global Memory
Redis       -> runtime/cache/temporary state
File Store  -> datasets and artifacts
MCP         -> external tools
```

---

# 4. Frontend — React

## Responsibilities

React handles the user-facing application:

- Chat interface
- Message rendering
- Dataset upload
- Dataset processing status
- Chat management
- Dataset management
- Charts
- Reports
- AI settings
- LLM provider configuration
- User clarification prompts
- Execution progress
- Errors and warnings

React should **not** contain Supervisor or agent orchestration logic.

The backend remains the source of truth for execution state.

## Communication

```text
React
  |
  +--> Chat API
  +--> Dataset API
  +--> Artifact API
  +--> Settings API
  |
  +--> SSE / WebSocket
          |
          v
       Execution events
```

The frontend should receive progress events such as:

```text
Planning analysis...
Analyzing dataset...
Running quantitative analysis...
Retrieving document context...
Validating result...
Generating response...
```

---

# 5. Backend — Python

Python is the main application language because the system requires LangGraph, data-analysis libraries, document processing, retrieval, LLM integrations, report generation, and MCP support.

A possible organization is:

```text
backend/
├── api/
├── agents/
├── orchestration/
├── runtime/
├── tools/
├── datasets/
├── ingestion/
├── retrieval/
├── memory/
├── state/
├── artifacts/
├── storage/
├── schemas/
├── security/
├── observability/
└── config/
```

This is a logical structure. Directory names can evolve during implementation.

---

# 6. FastAPI

FastAPI should be the application/API layer between React and the Python system.

Responsibilities:

- HTTP endpoints
- Request validation
- Authentication
- Chat operations
- Dataset operations
- File uploads
- Artifact access
- Execution control
- Streaming
- Settings
- Error responses

Conceptually:

```text
React
  |
  v
FastAPI
  |
  +--> Chat Service
  +--> Dataset Service
  +--> Agent Runtime
  +--> Artifact Service
  +--> Memory Service
  +--> Configuration Service
```

FastAPI should not contain the Supervisor's reasoning logic.

---

# 7. LangGraph

LangGraph is responsible for agent workflow orchestration.

It can manage:

- Supervisor workflow
- Agent invocation
- Conditional routing
- Execution loops
- Validation loops
- State transitions
- Pause/resume
- Human-in-the-loop interruptions where required

LangGraph should not become the application's general-purpose database or storage layer.

Application services remain responsible for persistent data and infrastructure.

---

# 8. Agent Architecture

The finalized V1 agent set should remain the project's source of truth:

1. Interaction Agent
2. Supervisor Agent
3. Memory Manager Agent
4. Data Strategist Agent
5. Report Agent
6. Validation Agent
7. Response Formatter Agent
8. Code Executor / Quant
9. Semantic Retriever / Qualitative Analyst

The architecture should not invent additional agents simply because a subsystem exists.

The system also contains:

- Analytical State / Whiteboard — **not an agent**
- Native tools — **not agents**
- MCP tools — external capabilities, **not agents**

The Supervisor remains the central analytical orchestrator.

---

# 9. Agent-to-Agent Communication

Agent-to-agent communication uses a strict JSON envelope.

Example:

```json
{
  "sender": "Supervisor",
  "receiver": "CodeExecutor",
  "action_type": "request_code_execution",
  "payload": {
    "analytical_goal": "Calculate Q3 revenue by region",
    "dataset_refs": ["dataset_123"]
  }
}
```

V1 should avoid arbitrary direct communication:

```text
Agent A -> Agent B -> Agent C
```

The preferred model is:

```text
Agent A
   |
   v
Supervisor
   |
   v
Agent B
```

This simplifies orchestration, permissions, logging, and debugging.

---

# 10. Agent-to-Tool Communication

Agent-to-tool communication is a different protocol.

An agent requests a tool:

```json
{
  "action_type": "tool_call",
  "tool_name": "execute_python",
  "parameters": {
    "python_code": "df['revenue'].sum()"
  }
}
```

The backend executes the actual function and returns:

```json
{
  "action_type": "tool_response",
  "tool_name": "execute_python",
  "status": "success",
  "result": "3500000"
}
```

The cycle is:

```text
Agent
  |
  | tool_call
  v
Agent Runtime
  |
  +--> validate
  +--> authorize
  +--> execute
  |
  v
Tool
  |
  | result
  v
Agent Runtime
  |
  | tool_response
  v
Agent
```

For production tracing, a `tool_call_id` should be included so every request can be paired unambiguously with its response.

---

# 11. Pydantic

Pydantic should validate all important structured boundaries.

Use it for:

- AgentTask
- AgentExecution
- AgentResult
- Agent-to-agent messages
- ToolCall
- ToolResponse
- Whiteboard updates
- Dataset metadata
- API requests/responses
- Validation results

Example:

```python
class ToolCall(BaseModel):
    tool_call_id: str
    action_type: Literal["tool_call"]
    tool_name: str
    parameters: dict
```

Pydantic validates structure, but authorization must still be performed by the runtime.

---

# 12. Agent Runtime

The Agent Runtime is a core application component, not another AI agent.

The Supervisor decides what should happen. The runtime performs the actual execution lifecycle.

```text
Supervisor
   |
   v
Agent Runtime
   |
   +--> Load agent configuration
   +--> Build context
   +--> Invoke LLM
   +--> Parse JSON
   +--> Validate output
   +--> Authorize tools
   +--> Execute tools
   +--> Inject tool results
   +--> Continue execution
   +--> Produce Agent Result
```

The runtime should also manage:

- timeouts
- retries
- execution IDs
- tool-call IDs
- resource limits
- cancellation
- logging
- failure handling

---

# 13. Tool Permission Matrix

V1 tool ownership should be explicit:

| Agent | Native Tools |
|---|---|
| Interaction Agent | None |
| Supervisor | `update_whiteboard`, `generate_chart` |
| Memory Manager | `update_global_memory` |
| Data Strategist | `web_search` |
| Report Agent | `create_report` |
| Validation Agent | None |
| Response Formatter | None |
| Code Executor | `execute_python`, `execute_sql` |
| Semantic Retriever | `semantic_search`, `read_full_page` |

The runtime must enforce this matrix.

For example, if Code Executor requests `generate_chart`, the runtime should reject it even if the LLM produced valid JSON.

---

# 14. Native Tools

The finalized V1 native tools are:

```text
update_whiteboard
generate_chart
execute_python
execute_sql
semantic_search
read_full_page
web_search
create_report
update_global_memory
```

MCP tools are separate and dynamically available according to explicit authorization.

---

# 15. DuckDB

DuckDB is the analytical SQL engine.

Use it for:

- Filtering
- Grouping
- Aggregation
- Joins
- Sorting
- Window functions
- Date analysis
- Analytical SQL over local data

Example:

```sql
SELECT
    region,
    SUM(revenue) AS total_revenue
FROM sales
WHERE quarter = 'Q3'
GROUP BY region;
```

The LLM decides the analytical operation, while DuckDB performs the actual calculation.

---

# 16. Python Analytics

The Code Executor can use:

- Pandas
- NumPy
- SciPy
- scikit-learn

Typical responsibilities:

```text
Pandas
    -> dataframe manipulation

NumPy
    -> numerical operations

SciPy
    -> statistical analysis

scikit-learn
    -> statistical/ML modeling
```

The tool should return deterministic results and evidence to the Supervisor.

---

# 17. Python Execution Sandbox

The Code Executor is a high-risk component because it executes model-generated code.

It should eventually enforce:

- Filesystem restrictions
- Network restrictions
- CPU limits
- Memory limits
- Execution timeout
- Process isolation
- Allowed package list
- Temporary workspace
- Cleanup

Conceptually:

```text
Code Executor
      |
      v
Execution Sandbox
      |
      +--> Python
      +--> Pandas
      +--> NumPy
      +--> SciPy
      +--> scikit-learn
      |
      v
Result
```

The sandbox should access only the required dataset/data-object references.

---

# 18. NoSQL Global Memory

NoSQL is used for persistent Global Memory.

Global Memory can contain intentionally retained user-level information such as:

- Analytical preferences
- Response-format preferences
- Other persistent preferences

It should not become a transcript store.

The Memory Manager is the gatekeeper:

```text
Memory Candidate
       |
       v
Memory Manager
       |
       v
Validation / classification
       |
       v
NoSQL Global Memory
```

The exact NoSQL product can remain an implementation decision as long as the application accesses it through a clear abstraction.

---

# 19. Redis

Redis should be used for temporary/runtime concerns rather than persistent Global Memory.

Potential uses:

- Active execution state
- Temporary state
- Caching
- Locks
- Rate limiting
- Queue coordination
- Streaming/session information

Separation:

```text
NoSQL
  -> persistent Global Memory

Redis
  -> temporary runtime/cache state
```

---

# 20. Analytical State / Whiteboard

The Whiteboard is a typed JSON object representing the current analytical work.

It is:

- Chat-scoped
- Temporary
- Structured
- Context-limited
- Exclusively written by Supervisor
- Accessed through a native tool

Example:

```json
{
  "current_goal": "Calculate Q3 revenue",
  "active_datasets": ["dataset_123"],
  "applied_filters": [
    {
      "field": "quarter",
      "operator": "=",
      "value": "Q3"
    }
  ],
  "established_facts": [],
  "pending_questions": [],
  "completed_operations": [],
  "status": "analysis_in_progress"
}
```

Other agents may return state suggestions, but they cannot directly modify the Whiteboard.

---

# 21. Vector Database

The Semantic Retriever handles unstructured information.

Pipeline:

```text
PDF / Word
    |
    v
Parser
    |
    v
Text / Sections
    |
    v
Chunking
    |
    v
Embeddings
    |
    v
Vector Database
    |
    v
Semantic Retriever
```

V1 retrieval tools:

```text
semantic_search()
read_full_page()
```

The vector database should be hidden behind a retrieval abstraction so the agent architecture is independent of the specific vector database.

---

# 22. Dataset-Centric Architecture

The internal system should use Dataset and Data Object references rather than making agents dependent on raw file paths.

Logical structure:

```text
Dataset
├── Source
├── Data Objects
│   ├── Tables
│   ├── Sheets
│   ├── Text Sections
│   └── Other Objects
├── Metadata Reference
├── Analytical State Reference
└── RAG Reference
```

Agents should communicate using:

```json
{
  "dataset_refs": ["dataset_123"],
  "data_object_refs": ["table_sales"]
}
```

rather than filesystem paths.

The application/runtime resolves references to actual storage.

This also makes later cloud migration easier.

---

# 23. File and Artifact Storage

Original datasets and generated artifacts should be stored outside operational database records.

V1 can use a local storage abstraction:

```text
storage/
├── datasets/
│   ├── original/
│   └── processed/
├── reports/
├── charts/
├── temporary/
└── exports/
```

The rest of the application should use a storage interface rather than hardcoded filesystem operations.

Later, local storage can be replaced by cloud object storage.

Original uploaded data should remain immutable.

---

# 24. Dataset Ingestion

V1 supports:

- Excel
- Word
- PDF

Recommended lifecycle:

```text
Upload
  |
  v
Register Dataset
  |
  v
Store Original
  |
  v
Detect Source Type
  |
  v
Parse
  |
  +--> Create Data Objects
  |
  +--> Generate Metadata
  |
  +--> Generate RAG representation
  |
  v
Dataset READY
```

Processing states can include:

```text
UPLOADING
PROCESSING
READY
FAILED
DELETED
```

The Supervisor should not analyze a dataset that is still processing.

---

# 25. Excel Processing

A workbook is represented as a Dataset.

Each sheet can become an individual Data Object while retaining the workbook relationship.

The ingestion process should inspect:

- Sheet names
- Headers
- Data types
- Actual tabular content
- Cross-sheet relationships/context
- Formatting-only sheets
- Reference/instruction sheets

Images are outside V1 scope.

---

# 26. Word/PDF Processing

Word and PDF documents should be converted into generic Data Objects.

The system should extract where possible:

- Text
- Sections
- Tables
- Metadata
- PDF page references
- Retrieval-ready chunks

Structured information should remain structured where possible, while RAG should handle retrieval-oriented content.

---

# 27. Data Strategist

The Data Strategist is a planning advisor.

Its role is:

> Determine what meaningful analysis could be performed.

It does not make the final execution decision.

Flow for an upload without a prompt:

```text
Dataset uploaded
      |
      v
Interaction Agent
      |
      v
Supervisor
      |
      +--> Global Memory
      |
      +--> Data Strategist
      |
      +--> Web Search when useful
      |
      v
Supervisor selects recommendations
      |
      v
Response Formatter
```

Recommendations must be grounded in the actual dataset.

---

# 28. Web Search

Web Search is a V1 capability.

It can provide external knowledge when the analytical workflow requires it.

One important use case is an uploaded dataset with no analytical prompt:

```text
Dataset
  |
  v
Supervisor
  |
  +--> Previous relevant knowledge?
  |
  +--> If insufficient: Web Search
```

Web Search is a tool, not an LLM provider.

Retrieved information should retain provenance such as source and retrieval time.

---

# 29. MCP

MCP is reserved for external tool calling.

It should not replace:

- Supervisor orchestration
- Whiteboard
- Global Memory
- Core Python execution
- Core SQL execution
- Validation
- Security

Architecture:

```text
Agent
  |
  v
MCP Client
  |
  v
External MCP Server
  |
  v
External Tool
```

External MCP servers should be treated as trust boundaries.

Controls should include:

- Authentication
- Authorization
- Tool permissions
- Timeouts
- Rate limits
- Credential protection
- Auditing
- Isolation

---

# 30. Validation

The Validation Agent is the final analytical quality gate.

Flow:

```text
Supervisor
    |
    v
Draft Result
    |
    v
Validation Agent
    |
    +---- PASS ----> Response Formatter
    |
    +---- FAIL ----> Supervisor
                         |
                         v
                    Re-orchestration
                         |
                         v
                    Validation
```

The validator should check:

- User requirements
- Constraints
- Correctness
- Completeness
- Evidence
- Relevant memory requirements
- Artifact consistency

Example output:

```json
{
  "pass": true,
  "score": 92,
  "critique_reason": "",
  "missing_elements": []
}
```

A strict circuit breaker prevents infinite validation loops.

---

# 31. Report Agent

The Report Agent is invoked when a report is requested.

Flow:

```text
Analysis
   |
   v
Supervisor
   |
   v
Report Agent
   |
   v
DOCX Artifact
   |
   v
Supervisor
   |
   v
Validation
```

It uses:

- Validated analytical results
- Findings
- Generated charts
- Relevant Global Memory preferences
- User-provided sample/template

A sample controls structure/style, not the analytical evidence.

---

# 32. Generate Chart

Chart generation is a native tool, not an agent.

The Supervisor determines:

- Whether visualization is needed
- Chart type
- Purpose
- Data to visualize

The tool produces the artifact:

```text
Supervisor
   |
   | generate_chart()
   v
Chart Tool
   |
   v
Chart Artifact
   |
   v
Supervisor
```

V1 supports:

- Bar
- Line
- Pie

The tool should preferably receive derived/aggregated data rather than unnecessarily large raw datasets.

---

# 33. Response Formatter

The Response Formatter creates the final user-facing answer.

It receives:

- Validated facts
- Findings
- Relevant artifacts
- Relevant presentation preferences
- Necessary selected chat context

It should not:

- Perform analysis
- Recalculate results
- Modify numerical findings
- Modify the Whiteboard
- Bypass validation

Its responsibility is presentation.

---

# 34. Memory Architecture

The system separates:

```text
Global Memory
    -> persistent user-level information

Chat Memory
    -> compressed important context for one chat

Recent Conversation Context
    -> high-fidelity recent messages

Analytical State
    -> current analytical work

RAG
    -> semantic retrieval

Execution Logs
    -> complete historical execution trace
```

These concepts should not be merged into one generic memory system.

---

# 35. Task and Execution Model

A logical task is different from an execution attempt.

Example:

```text
Task:
Calculate Q3 revenue

Execution #1:
Failed

Execution #2:
Succeeded
```

Identifiers should include:

```text
task_id
execution_id
tool_call_id
```

This makes retries and tracing explicit.

---

# 36. Execution Lifecycle

A useful lifecycle is:

```text
CREATED
   |
   v
QUEUED
   |
   v
RUNNING
   |
   v
WAITING_FOR_TOOL
   |
   v
RUNNING
   |
   v
COMPLETED
```

Alternative terminal states:

```text
FAILED
TIMED_OUT
CANCELLED
```

Human-in-the-loop may introduce:

```text
AWAITING_USER
```

The exact lifecycle can be refined during implementation.

---

# 37. Error Handling

Errors should be structured rather than returned as arbitrary strings whenever practical.

Example:

```json
{
  "type": "execution_error",
  "code": "COLUMN_NOT_FOUND",
  "message": "Column 'revenue' does not exist.",
  "recoverable": true
}
```

Potential error categories:

```text
COLUMN_NOT_FOUND
INVALID_TOOL_PARAMETERS
PYTHON_EXECUTION_ERROR
SQL_EXECUTION_ERROR
TOOL_TIMEOUT
AGENT_TIMEOUT
PERMISSION_DENIED
DATASET_NOT_READY
DATASET_NOT_FOUND
RAG_RETRIEVAL_ERROR
LLM_ERROR
VALIDATION_FAILURE
```

This allows the runtime and Supervisor to distinguish recoverable and non-recoverable failures.

---

# 38. Retry Strategy

Different retry mechanisms should remain conceptually separate.

### Tool Retry

The agent receives an error and corrects its tool request.

```text
Python Error
    |
    v
Code Executor
    |
    v
Corrected Python
```

### Agent Execution Retry

Used for transient LLM or infrastructure failures.

### Validation Retry

Used when the Validator rejects the result.

Validation should have a hard maximum number of correction loops.

---

# 39. LLM Provider Abstraction

Agents should not know whether their model is running locally or through an API.

Conceptually:

```text
Agent
  |
  v
LLM Provider Interface
  |
  +--> Ollama
  |
  +--> API Provider
  |
  +--> Cloud Provider
```

Agent configuration can contain:

- Model
- Temperature
- Max completion tokens

Developer defaults should exist, while supported user customization can override them.

---

# 40. Local-First Architecture

V1 is a locally installed application.

However, the architecture should avoid hardcoding local implementation details into business logic.

Bad:

```text
C:\Users\...\sales.xlsx
```

Better:

```text
Dataset Reference
       |
       v
Storage Abstraction
       |
       +--> Local filesystem
       |
       +--> Cloud storage later
```

The same principle applies to LLM providers and vector storage.

---

# 41. Observability

Observability should be included from the beginning.

A trace should make it possible to understand:

```text
Chat
 |
 +--> Task
       |
       +--> Agent Execution
              |
              +--> Tool Call
              |
              +--> Tool Response
              |
              +--> Agent Result
       |
       +--> Supervisor Decision
       |
       +--> Validation
```

Useful identifiers:

```text
user_id
chat_id
task_id
execution_id
agent_id
tool_call_id
timestamp
status
duration
error
input_payload
output_payload
```

Tool requests and responses should be traceable as paired events.

---

# 42. Security Priorities

Security should focus first on the highest-risk components.

Priority areas:

1. Python execution sandbox
2. File access
3. Tool authorization
4. MCP external tools
5. Credentials/secrets
6. Authentication
7. Dataset isolation
8. Artifact access
9. Prompt/tool injection defenses
10. Audit logging

Security controls should be implemented in application/runtime code rather than relying on prompts.

---

# 43. Why Modular Monolith for V1

Do not start with many independent microservices.

A modular monolith is more appropriate for a locally installed V1:

```text
Python Application
│
├── FastAPI
├── LangGraph
├── Agent Runtime
├── Agents
├── Native Tool Runtime
├── Dataset/Ingestion
├── Retrieval
├── Memory
├── Storage
├── Validation
└── Observability
```

Supporting stores can remain separate:

```text
NoSQL
Redis
Vector DB
```

If a component later needs independent scaling or deployment, it can be extracted.

---

# 44. Cloud Migration

The interfaces should allow these substitutions:

| V1 | Future Hosted Version |
|---|---|
| Local React/App | Hosted React |
| FastAPI | Scaled API |
| LangGraph | Worker/orchestration layer |
| Local file storage | Object storage |
| NoSQL | Managed NoSQL |
| Redis | Managed Redis |
| Local vector DB | Hosted vector DB |
| Ollama | Cloud/API LLM |
| Local sandbox | Isolated execution service |

The objective is to preserve interfaces while changing implementations.

---

# 45. Recommended V1 Technology Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | React | User interface |
| API | FastAPI | Backend API |
| Backend | Python | Application logic |
| Orchestration | LangGraph | Agent workflow |
| Contracts | Pydantic | Schema validation |
| SQL Analytics | DuckDB | Analytical SQL |
| Dataframes | Pandas | Data manipulation |
| Numerical | NumPy | Numerical computation |
| Statistics | SciPy | Statistical analysis |
| ML | scikit-learn | Statistical/ML operations |
| Global Memory | NoSQL | Persistent memory |
| Runtime | Redis | Temporary state/cache |
| Retrieval | Vector DB | Semantic search |
| Storage | Local abstraction | Datasets/artifacts |
| Local LLM | Ollama | Local model runtime |
| API LLM | Provider APIs | External models |
| External tools | MCP | External integrations |
| Streaming | SSE/WebSocket | Live execution updates |
| Reports | python-docx | DOCX generation |
| Charts | Python/JS chart library | Visualization |
| Observability | Structured logs/traces | Debugging and monitoring |

---

# 46. Suggested Backend Module Structure

```text
backend/
│
├── api/
│   ├── chat.py
│   ├── datasets.py
│   ├── artifacts.py
│   └── settings.py
│
├── agents/
│   ├── interaction/
│   ├── supervisor/
│   ├── memory_manager/
│   ├── data_strategist/
│   ├── report/
│   ├── validation/
│   ├── response_formatter/
│   ├── code_executor/
│   └── semantic_retriever/
│
├── orchestration/
│   ├── graph.py
│   ├── routing.py
│   └── lifecycle.py
│
├── runtime/
│   ├── agent_runtime.py
│   ├── tool_runtime.py
│   ├── context_builder.py
│   └── permissions.py
│
├── tools/
│   ├── execute_python.py
│   ├── execute_sql.py
│   ├── generate_chart.py
│   ├── semantic_search.py
│   ├── read_full_page.py
│   ├── web_search.py
│   ├── create_report.py
│   ├── update_whiteboard.py
│   └── update_global_memory.py
│
├── datasets/
├── ingestion/
├── retrieval/
├── memory/
├── state/
├── artifacts/
├── storage/
├── schemas/
├── security/
├── observability/
└── config/
```

This is a starting structure, not a requirement to create every module on day one.

---

# 47. Technology Decision Summary

The V1 technology baseline is:

```text
React
    |
    v
FastAPI
    |
    v
Python Application
    |
    v
LangGraph
    |
    v
Supervisor
    |
    +--> Specialized Agents
    |
    +--> Native Tools
    |
    +--> MCP
```

Data/knowledge infrastructure:

```text
DuckDB
    -> analytical SQL

Pandas / NumPy / SciPy / sklearn
    -> quantitative analysis

Vector DB
    -> semantic retrieval

NoSQL
    -> Global Memory

Redis
    -> runtime/cache

Local Storage
    -> datasets and artifacts
```

Model infrastructure:

```text
LLM Provider Interface
       |
       +--> Ollama
       |
       +--> External APIs
```

---

# 48. Implementation Philosophy

The important decision is not the number of libraries.

It is maintaining clear responsibility boundaries:

```text
LLM
    -> reasoning / interpretation

Supervisor
    -> orchestration / delegation / evaluation

Specialized Agents
    -> focused reasoning

Native Tools
    -> deterministic capabilities

Agent Runtime
    -> execution / authorization / validation

DuckDB / Python
    -> actual computation

Vector DB
    -> semantic retrieval

NoSQL
    -> persistent Global Memory

Redis
    -> temporary runtime state

Storage
    -> datasets and artifacts

React
    -> presentation

FastAPI
    -> application interface

LangGraph
    -> workflow orchestration
```

If these boundaries remain stable, the locally installed V1 can evolve into a hosted production system without redesigning the entire agent architecture.

---

# 49. V1 Principle

> **Keep V1 modular, not unnecessarily distributed.**

Build a well-structured Python application with strong interfaces between agents, tools, runtime, storage, retrieval, memory, and API layers.

Do not add technologies or agents simply to make the architecture look more "production grade."

Production quality comes from:

- Clear boundaries
- Deterministic execution
- Strict contracts
- Authorization
- Sandboxing
- Validation
- Observability
- Predictable failure handling
- Testability
- Replaceable infrastructure

The technology stack should support those properties rather than become the architecture itself.


# 50. AnalyticsFlow Storage Architecture: Redis + NoSQL

This architecture completely separates transient state management from persistent storage. By routing high-frequency graph transitions through Redis and mapping strict Pydantic JSON schemas directly into a NoSQL document store, AnalyticsFlow eliminates ORM overhead and API latency bottlenecks.

## 1. Redis: The High-Speed State Engine

Redis operates entirely in RAM, handling the sub-millisecond read/writes required by the LangGraph orchestrator and the active chat session.

### Layer 1: Recent Memory (Sliding Window)

- **Data Structure:** Redis List.
- **Mechanism:** When a new user or agent message is generated, the backend executes an `LPUSH`. To enforce the strict 6-message context limit, it immediately follows with an `RPOP` to evict the oldest message.
- **Lifespan:** Ephemeral. Cleared when the session ends or TTL expires.

### The Analytical State (LangGraph Checkpointer)

- **Data Structure:** Redis Key-Value (Serialized JSON).
- **Mechanism:** Using LangGraph's native `RedisSaver`, the `WhiteboardState` object is serialized and pushed to Redis at every node transition (e.g., Interaction → Supervisor). This guarantees the Supervisor always reads the latest facts instantly without disk I/O.
- **Lifespan:** Persists during the active analytical task. Resets when the task is marked as completed.

### Background Task Queuing

- **Data Structure:** Redis Pub/Sub or Streams.
- **Mechanism:** Messages evicted from Layer 1 are dropped into a Redis queue. A background Python worker immediately picks them up to execute the Layer 2 summarization LLM call asynchronously.

## 2. NoSQL: The Persistent Storage Layer

A document database natively stores JSON. This eliminates translation layers between your Pydantic schemas, agent JSON envelopes, and the database.

### Layer 2: Chat Memory (Rolling Session Summary)

- **Schema:** `{ session_id: "xyz", current_summary: "...", last_updated: "ISO-8601" }`
- **Mechanism:** The background summarization worker fetches the active summary by `session_id`, generates the delta summary, and overwrites the document field.
- **Lifespan:** Persistent. Kept until the user explicitly deletes the thread.

### Layer 3: Global Memory (The Memory Manager)

- **Schema:** `{ user_id: "123", preferences: { formatting: "...", constraints: "..." } }`
- **Mechanism:** The Memory Manager agent uses the `$set` operator to instantly overwrite specific preference keys (e.g., updating `chart_style` from "pie" to "bar"). This prevents contradictory rules from stacking up over time.
- **Lifespan:** Permanent. Injected into the Supervisor's prompt payload at the start of every new session.

## 3. Telemetry & Middleware Logging

Your OpenTelemetry trace and span logs are naturally suited for a document database because payloads vary wildly depending on the agent.

- **Implementation:** The `@capture_event` Python decorator dumps the `input_payload` and `output_payload` dictionaries directly into a `telemetry_logs` collection.
- **Query Advantage:** NoSQL indexes nested JSON natively. You can query `db.telemetry_logs.find({ "agent": "CodeExecutor", "attributes.latency_ms": { $gt: 2000 } })` to instantly surface bottlenecks without complex SQL joins.