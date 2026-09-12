# Data Analyst Multi-Agent System

## Finalized Architecture Decisions

---

## 1. System Overview

The system is a **supervisor-based multi-agent Data Analyst system** designed to analyze structured and unstructured datasets through specialized analytical agents.

The system is designed around a central **Supervisor Agent** that coordinates specialized agents, manages analytical execution, evaluates intermediate results, and determines when an analytical task is complete.

The system is intended to provide a user experience similar to modern conversational AI systems such as ChatGPT or Gemini while using a custom multi-agent analytical architecture internally.

### Core architectural principle

> The Supervisor decides what needs to happen, delegates the work, evaluates what comes back, and decides whether the analytical task is complete.

The system separates:

* User interaction
* Dataset processing
* Analytical knowledge
* Memory
* Agent orchestration
* Specialized analysis
* Tool execution
* Validation
* Synthesis
* Visualization
* Logging and observability

This separation prevents individual agents from becoming responsible for unrelated system-level concerns.

---

# 2. V1 Deployment Model

## 2.1 Locally Installed Application

V1 is a **locally installed application**.

The user downloads and runs the application on their own system.

However, "local" does **not** mean that the entire system must operate offline.

The application can use either:

1. A locally running LLM
2. An API-based/cloud LLM

Therefore, application deployment location and LLM execution location are independent.

### V1 model

```text
User
 │
 ▼
Locally Installed Application
 │
 ├── Agent Runtime
 ├── Supervisor
 ├── Specialized Agents
 ├── Dataset Storage
 ├── Analytical Knowledge
 ├── Memory
 ├── Internal Tools
 │
 ├── LLM Abstraction
 │     ├── Local LLM
 │     └── API / Cloud LLM
 │
 ├── Web Search
 │
 └── MCP Client
        │
        ▼
   External MCP Servers
```

---

## 2.2 Supported LLM Execution Models

### Local LLM

The user can run an LLM locally on their system.

For example:

```text
Application
    ↓
LLM Abstraction
    ↓
Ollama
    ↓
Local Model
```

The application should be capable of detecting and communicating with the local model runtime.

---

### API-Based LLM

The user can instead configure an API-based or cloud LLM provider.

```text
Application
    ↓
LLM Abstraction
    ↓
API Provider
    ↓
Cloud LLM
```

The agents should not need to know whether the selected model is local or remote.

---

## 2.3 Unified LLM Abstraction

The system should use a unified provider abstraction.

```text
                    Agent
                      │
                      ▼
              LLM Abstraction
                /           \
               /             \
       Local Provider      API Provider
             │                  │
          Ollama          Cloud/API LLM
```

Agents interact with the abstraction rather than directly depending on a particular model provider.

This allows the same agent architecture to work with:

* Local models
* API models
* Future cloud deployments

without changing the agent's core logic.

---

# 3. Web Search in V1

Web Search is an active V1 capability.

It is **not** limited to future versions.

Web Search is treated as a tool/capability rather than an LLM provider.

```text
Agent
 │
 ├── Native Internal Tools
 │
 ├── Web Search
 │
 └── MCP External Tools
```

Web Search may be used when the system needs external information.

One important V1 use case is **analysis recommendation when the user uploads data without specifying what analysis they want**.

---

# 4. MCP Architecture

MCP is used **only for external tool calling**.

MCP is not the foundation of the agent architecture.

It should not be used as the core mechanism for:

* Agent orchestration
* Supervisor logic
* Memory
* Analytical Knowledge
* Internal Python execution
* Internal SQL execution
* Validation
* Core security architecture

---

## 4.1 Native Tools vs MCP Tools

The architecture separates internal and external tools.

```text
Agent
 ├── Native Tool
 │      ↓
 │   Internal System
 │
 └── MCP Tool
        ↓
     External System
```

### Native tool calling

Used for internal capabilities such as:

* Internal data analysis
* Python execution
* SQL execution
* Analytical Knowledge access
* Internal system operations

### MCP

Used when an agent needs to communicate with an external system through an MCP server.

---

## 4.2 Agent-Level MCP Access

Specialized agents may directly call MCP tools themselves.

The Supervisor coordinates the overall workflow but does not need to implement MCP internally.

Each agent has an explicit list of tools it is allowed to use.

Therefore:

```text
Agent A
 ├── Tool 1
 ├── Tool 2
 └── MCP Tool X

Agent B
 ├── Tool 3
 └── MCP Tool Y
```

Agents do not automatically receive access to every available tool.

---

## 4.3 MCP Security Boundary

External MCP servers are treated as trust boundaries.

The system should eventually provide controls for:

* Authentication
* Authorization
* Tool permissions
* Resource permissions
* Rate limits
* Timeouts
* Credential management
* Tenant isolation
* Auditing

Credentials should not unnecessarily be exposed to model prompts.

---

# 5. User Account and Chat Architecture

The user account acts as the top-level container/workspace.

```text
User Account
│
├── Chat 1
│    ├── Datasets
│    ├── Analytical State
│    ├── Chat Memory
│    └── Conversation
│
├── Chat 2
│    ├── Datasets
│    ├── Analytical State
│    ├── Chat Memory
│    └── Conversation
│
└── Chat 3
     ├── Datasets
     ├── Analytical State
     ├── Chat Memory
     └── Conversation
```

Each chat has its own analytical context.

---

# 6. Dataset Ownership

Datasets are **chat-owned**.

A dataset uploaded into one chat belongs to that chat's analytical workspace.

Datasets do not automatically persist between different chats.

Multiple datasets can be attached to the same chat.

```text
Chat
│
├── Dataset A
├── Dataset B
├── Dataset C
└── Dataset D
```

The system should maintain relationships between datasets when required for analysis.

---

# 7. Dataset Sources

V1 primarily supports:

* Excel
* Word
* PDF

Databases and other external data sources are planned for future versions.

MCP is nevertheless included in V1 for external tool integration.

The system should not be designed around files as the fundamental analytical abstraction.

Instead, every source is converted into a generic **Dataset** representation.

---

# 8. Generic Dataset Abstraction

The fundamental analytical abstraction is a generic Dataset/Data Object rather than a file.

For example:

```text
Excel File
    ↓
Dataset
    ↓
Data Objects
```

Similarly:

```text
PDF
    ↓
Dataset
    ↓
Data Objects
```

and:

```text
Word Document
    ↓
Dataset
    ↓
Data Objects
```

File type is treated as an ingestion/source detail.

The internal analytical system works with standardized representations.

---

# 9. Dataset Data Model

A dataset follows this logical structure:

```text
Dataset
├── Source
├── Data Objects
│   ├── Tables
│   ├── Text Sections
│   ├── Sheets
│   └── Other Structured Objects
├── Metadata Reference
├── Analytical State Reference
└── RAG Reference
```

This is a **logical data model**, not a new independent subsystem.

The data objects are stored within the existing dataset/data storage layer associated with the chat.

---

# 10. Dataset Lifecycle

Datasets are processed when they are attached to a chat.

The original user-provided data is never modified.

Instead, the system creates internal/derived representations.

```text
Original Dataset
      │
      ├── Raw Source
      │
      ├── Structured Data Objects
      │
      ├── Metadata
      │
      ├── Analytical State Context
      │
      └── RAG Representation
```

The raw source remains the source of truth.

---

# 11. Active and Passive Dataset Buckets

Datasets have two logical states.

## Active Dataset Bucket

Active datasets are currently available for analytical work.

They are maintained for:

* Current analysis
* Retrieval
* RAG
* Analytical context

```text
Active Dataset
     ↓
Available for analysis
     ↓
RAG maintained
```

---

## Passive Dataset Bucket

When the user explicitly says:

> "Don't use that dataset."

the dataset is moved into the passive bucket.

```text
Active Dataset
      ↓
User says "don't use it"
      ↓
Passive Dataset
```

Passive datasets are not maintained for active RAG usage.

They remain available according to the dataset lifecycle rules until the user deletes them.

---

# 12. Dataset Deletion

The user can manually delete a dataset.

Deleting a dataset permanently removes that dataset from the system's database/storage.

Deletion applies only to the selected dataset.

It does not delete:

* Other datasets
* Other chats
* The user's entire account
* Other unrelated analytical knowledge

---

# 13. Dataset Upload UX

The user can upload multiple files at once.

The primary V1 upload mechanism is:

```text
Chat Input
     │
     └── "+"
          ↓
      File Explorer
          ↓
      Select Files
```

Drag-and-drop is not initially required for V1.

If V1 development finishes early, drag-and-drop may be added.

The system should not impose a fixed file-count limit initially.

Instead, the system should dynamically manage processing and context requirements so that the Supervisor does not exhaust its available context.

---

# 14. Uploading Files at Any Point

Users can upload files at any point in an existing conversation.

The experience should resemble modern conversational AI systems.

For example:

```text
User
 ↓
Question
 ↓
Analysis
 ↓
Upload another dataset
 ↓
Continue analysis
```

The system should update the relevant dataset, metadata, RAG, and analytical context accordingly.

---

# 15. File Processing

Every newly attached document is analyzed during processing.

Processing produces:

* Structured dataset/data objects
* Metadata
* Analytical State context
* RAG/vector representation

```text
Uploaded File
      ↓
Document Processing
      │
      ├── Data Objects
      ├── Metadata
      ├── Analytical State Context
      └── RAG Representation
```

The UI should communicate that processing/analysis is occurring.

---

# 16. New Chat Upload Flow

When a user starts a new chat and uploads documents:

```text
User
 │
 │ Documents + Optional Prompt
 ▼
Gateway / Application Layer
 │
 ├──────────────────────────┐
 │                          │
 ▼                          ▼
Structured Analytical       Document
Request                     Processing
 │                          │
 ▼                          ├── Metadata
Supervisor                   ├── Data Objects
                            ├── Analytical State Context
                            └── RAG Representation
 │
 ▼
Planning
 │
 ▼
Agent Execution
```

Document processing and analytical request handling can occur in parallel where appropriate.

---

# 17. Excel Processing

For Excel workbooks:

```text
Excel Workbook
│
├── Sheet 1
├── Sheet 2
├── Sheet 3
└── Sheet N
```

Each workbook is represented in the Dataset/File section of the chat.

Individual sheets are represented separately while retaining the workbook-level relationship/context.

The system automatically inspects all sheets.

It should identify:

* Headers
* Data types
* Actual tabular content
* Relationships between sheets
* Context across sheets
* Formatting-only content
* Instruction/reference sheets

The V1 processing approach uses the previously selected Option A.

Image handling is not part of V1 and is planned for a future version.

---

# 18. Word and PDF Processing

Word and PDF documents are converted into generic Dataset/Data Object representations.

The system should distinguish appropriately between:

* Text
* Tables
* Structured content
* Other useful analytical objects

The system should extract structured information whenever possible rather than treating the entire document only as RAG content.

RAG remains available for information that is best represented/retrieved semantically.

---

# 19. Analytical Knowledge System

Analytical Knowledge is a dedicated system.

```text
Analytical Knowledge
│
├── Dataset Metadata
├── Analytical State
└── RAG Results
```

These are logically distinct components.

They should not be merged into a single generic memory/vector database.

---

# 20. Dataset Metadata

Dataset Metadata contains structural and descriptive information about the dataset.

Examples include:

* Dataset identity
* Source information
* File type
* Tables
* Sheets
* Columns
* Data types
* Relationships
* Structural characteristics

Metadata is primarily derived from deterministic processing and ingestion.

---

# 21. Analytical State

Analytical State represents the current state of analytical work in a chat.

It may contain:

* Current analytical objective
* Important findings
* Decisions
* Filters
* Relevant discoveries
* Unresolved questions
* Verification status
* Important analytical context

Analytical State is **not the same thing as memory**.

It represents the state of the work rather than long-term information about the user.

Analytical State belongs to the chat.

---

# 22. RAG

RAG is a retrieval mechanism.

It should not become a dumping ground for every piece of system information.

Structured information should remain structured.

RAG is used where semantic retrieval is useful, particularly for:

* Document content
* Textual information
* Relevant findings
* Policy/reference information
* Other retrieval-oriented content

Structured Analytical State remains stored structurally.

---

# 23. Analytical Knowledge Access

Agents should not directly access the database or vector database.

Instead:

```text
Agent
  ↓
Analytical Knowledge Tool
  ↓
Knowledge Manager
  ↓
Metadata / Analytical State / RAG
```

The Knowledge Manager handles:

* Reading state
* Updating state
* Retrieval
* Validation
* Permissions
* Provenance
* Conflict handling
* Normalization
* Indexing
* Retrieval management

The Knowledge Manager is a management layer/tool backend.

It is not an analytical agent.

---

# 24. Analytical State Agent

Unlike basic Metadata Management, Analytical State management requires reasoning.

Therefore, the system includes an **Analytical State Agent**.

Analysis agents can propose potential state updates.

```text
Analysis Agent
      ↓
Potential State Update
      ↓
Analytical State Agent
      ↓
Evaluate Relevance
      │
      ├── Important → Update State
      │
      └── Not Important → Reject
```

The Analytical State Agent determines whether newly discovered information is important enough to become analytical state.

The Supervisor can read Analytical State but should not directly own its modification.

---

# 25. Conflicting Findings

Conflicting findings should not simply overwrite one another.

For example:

```text
SQL Analyst
    ↓
Revenue decline = 18.4%

Python Analyst
    ↓
Revenue decline = 21.7%
```

Both findings can initially be preserved.

```text
Analytical State
│
├── Finding A: 18.4%
└── Finding B: 21.7%
```

A later verification process can determine which result is correct or explain the difference.

This preserves analytical provenance and prevents silent data loss.

---

# 26. Memory Architecture

Memory and Analytical Knowledge are separate systems.

```text
MEMORY
│
├── Global Memory
└── Chat Memory

ANALYTICAL KNOWLEDGE
│
├── Dataset Metadata
├── Analytical State
└── RAG Results
```

---

# 27. Global Memory

Global Memory is account-wide and persists across chats.

It contains useful long-term information such as:

* User preferences
* Long-term instructions
* Useful recurring preferences
* Relevant historical interaction patterns

Global Memory answers:

> "What should the system remember about this user across chats?"

---

# 28. Chat Memory

Chat Memory belongs to an individual chat.

It stores compressed, important information from the conversation.

It may contain:

* Conversation objectives
* Important decisions
* Findings
* Unresolved questions
* Important context

It is not a complete transcript.

---

# 29. Recent Conversation Context

Recent Conversation Context is the short-term high-fidelity conversation context.

It represents what the user and system recently discussed.

It is not a persistent memory layer.

The system should manage it using context/token budgets rather than relying on a rigid number of messages.

---

# 30. Global Memory Manager

Global Memory is managed by a dedicated **Memory Manager**.

The Memory Manager acts as the gatekeeper for persistent Global Memory.

Potential memory candidates can originate from:

* User input
* Gateway
* Agents
* Background processes

But persistent Global Memory should be evaluated and managed by the Memory Manager.

Responsibilities include:

* Candidate evaluation
* Extraction
* Classification
* Deduplication
* Updating
* Conflict resolution
* Consolidation
* Deletion
* Memory quality maintenance

---

# 31. Global Memory Example

A structured memory representation can look like:

```json
{
  "memory_id": "mem_123",
  "type": "preference",
  "content": "User prefers bar charts when appropriate.",
  "scope": "global",
  "confidence": 0.94,
  "created_at": "...",
  "updated_at": "..."
}
```

Explicit user instructions such as:

> "From now on, use bar charts when appropriate."

should have stronger memory significance than a one-time request such as:

> "Show me a bar chart."

---

# 32. Background Chat Memory Service

Chat Memory is maintained by a background service.

It can use LLM-based summarization/extraction.

It may update Chat Memory after:

* Context growth
* Important decisions
* Analytical milestones
* Natural checkpoints
* Periodic background processing

The exact trigger mechanism can be finalized later.

---

# 33. Memory Retrieval

Components should retrieve only relevant memory rather than dumping the entire memory store into an agent context.

The Supervisor can access relevant:

* Global Memory
* Chat Memory

Other agents may receive relevant memory when necessary.

Synthesis may also use relevant Global Memory for presentation preferences.

---

# 34. Supervisor Agent

The Supervisor Agent is the central analytical orchestrator.

### Definition

> The Supervisor Agent is the central analytical orchestrator responsible for interpreting an already-structured analytical request, planning the required execution, selecting and coordinating specialized agents and tools, providing them with appropriate context, evaluating their outputs, determining whether additional work is required, handling analytical execution failures, and producing a structured analytical result for the Synthesis Agent.

---

# 35. Supervisor Ownership

The Supervisor owns:

* Analytical task planning
* Agent orchestration
* Delegation
* Agent coordination
* Agent result evaluation
* Completion decisions
* Analytical execution flow

---

# 36. Supervisor Does Not Own

The Supervisor should not:

* Handle user-facing conversation
* Create/manage Chat Memory
* Create/manage Global Memory
* Create basic metadata
* Directly own Analytical State
* Directly modify original user data
* Implement tools
* Implement RAG
* Format the final response
* Render final charts/UI

---

# 37. Supervisor Responsibilities

The Supervisor performs the following major functions:

1. Understand the structured analytical request
2. Build an execution plan
3. Select specialized agents
4. Delegate tasks
5. Provide relevant context
6. Evaluate agent results
7. Decide whether more work is necessary
8. Coordinate iterative execution
9. Handle analytical failures
10. Return a structured analytical result
11. Ask the user for clarification when necessary

---

# 38. Supervisor Context

The Supervisor can access relevant:

* Global Memory
* Chat Memory
* Recent Conversation Context
* Dataset Metadata
* Analytical State
* RAG results

However, it should not blindly send all available information to every agent.

The Supervisor should provide each agent only the context relevant to its assigned task.

This reduces:

* Context usage
* Token consumption
* Irrelevant information
* Reasoning noise

---

# 39. Analysis Recommendation When No Prompt Is Provided

This is a specific V1 Supervisor responsibility.

When the user uploads a dataset but provides **no analysis prompt**, the system should not blindly assume what analysis the user wants.

Instead, the Supervisor should recommend appropriate analyses.

The recommendation process is:

```text
User uploads dataset
       ↓
No analysis prompt
       ↓
Supervisor
       ↓
Check relevant Global Memory
       ↓
Previous similar analysis available?
       │
       ├── YES
       │    ↓
       │  Use previous analysis as recommendation context
       │
       └── NO / Insufficient
            ↓
         Web Search
            ↓
      Research suitable
      analysis approaches
            ↓
       Generate recommendations
            ↓
          User
```

---

# 40. Global Memory-Based Recommendations

The Supervisor should first use relevant Global Memory.

For example:

```text
New Dataset
    ↓
Supervisor checks Global Memory
    ↓
Previous similar dataset/analysis
    ↓
User previously requested:
    - Analysis A
    - Analysis B
    - Analysis C
    ↓
Supervisor recommends relevant analyses
```

This allows recommendations to reflect the user's previous analytical behavior.

The recommendation should only use memories that are actually relevant to the current dataset/task.

---

# 41. Web Search-Based Recommendations

If useful prior analysis is not available in Global Memory, the Supervisor can use Web Search.

The purpose is to research what analytical approaches are appropriate for the type of data that was uploaded.

For example:

```text
Dataset characteristics
        ↓
Supervisor identifies dataset type
        ↓
Web Search
        ↓
Research relevant analytical methods
        ↓
Supervisor evaluates applicability
        ↓
Analysis Recommendations
```

Web Search results should be treated as supporting information rather than automatically becoming analytical conclusions.

The Supervisor remains responsible for deciding whether a recommended analysis actually makes sense for the uploaded data.

---

# 42. User Confirmation for Recommendations

When there is no explicit analysis prompt, the Supervisor provides analysis recommendations to the user.

The user can then select or confirm the desired analysis.

Conceptually:

```text
Upload Dataset
      ↓
Supervisor recommends:
      ├── Analysis A
      ├── Analysis B
      ├── Analysis C
      └── Analysis D
      ↓
User selects / confirms
      ↓
Supervisor executes
```

The system should maintain the conversational experience rather than forcing users to manually configure an analytical workflow.

---

# 43. Agent Communication

V1 uses **Supervisor-mediated agent communication**.

Agents do not directly communicate arbitrarily with one another.

```text
Agent A
   ↓
Supervisor
   ↓
Agent B
```

This provides:

* Traceability
* Centralized coordination
* Easier debugging
* Clear ownership
* Controlled context sharing

---

# 44. Agent Result Evaluation

The Supervisor does not blindly trust specialized-agent results.

The execution pattern is:

```text
Agent
 ↓
Result
 ↓
Supervisor
 ↓
Validate Assigned Subtask
 ↓
Accept / More Work / Retry / Reject
```

The Supervisor determines whether the result satisfies the assigned subtask.

---

# 45. Overall Validation

In addition to Supervisor-level result evaluation, the system includes a dedicated **Validation Agent** for final analytical validation.

```text
Supervisor
    ↓
Final Analytical Result
    ↓
Validation Agent
    ↓
Evaluate
```

The Validation Agent should evaluate the result against:

* User request
* Dataset/data objects
* Analytical State
* Execution evidence

The exact scoring model and threshold will be finalized later.

---

# 46. Validation Failure Loop

If the validation score is below the configured threshold:

```text
Supervisor
    ↓
Final Result
    ↓
Validation Agent
    ↓
Score below threshold
    ↓
Validation Feedback
    +
Supervisor Result
    ↓
Supervisor
    ↓
Rework / Re-run Analysis
    ↓
Validation Again
```

The Validator should have access to the underlying evidence rather than merely judging whether the final answer "looks correct."

---

# 47. Supervisor Execution Loop

The basic Supervisor loop is:

```text
PLAN
  ↓
DELEGATE
  ↓
RECEIVE RESULT
  ↓
EVALUATE
  ↓
COMPLETE?
  ├── YES → FINISH
  │
  └── NO → NEXT STEP
```

The Supervisor can execute multiple analytical steps when required.

---

# 48. Production Execution Controls

The Supervisor should eventually have execution limits including:

* Maximum iterations
* Maximum agent calls
* Maximum tool calls
* Execution timeout
* Token budget
* Retry limits
* Failure threshold

These controls prevent infinite loops and uncontrolled resource consumption.

---

# 49. Human-in-the-Loop

The system should behave similarly to modern conversational AI systems.

Normally, analysis should proceed automatically.

However, if the Supervisor is blocked or requires information that cannot reasonably be inferred, it can ask the user.

```text
Supervisor
    ↓
Needs clarification
    ↓
User
    ↓
Answer
    ↓
Gateway
    ↓
Supervisor
    ↓
Continue task
```

The workflow should therefore support pausing and resuming analytical execution.

---

# 50. Error Handling

Tool failures are returned to the agent as error messages.

```text
Agent
 ↓
Tool Call
 ↓
Tool Failure
 ↓
Error Message
 ↓
Agent
```

The agent can then decide whether to retry.

---

# 51. Retry Policy

The maximum retry limit is:

> **2 retries per agent per tool.**

Therefore:

```text
Tool Call
   ↓
Failure
   ↓
Retry 1
   ↓
Failure
   ↓
Retry 2
   ↓
Failure
   ↓
Broader Error Handling
```

The agent should not retry indefinitely.

---

# 52. Broader Error Handling System

If failures occur across more than two tools, a broader error-handling mechanism takes responsibility.

This system should:

* Capture the broader failure
* Log the failure
* Make the failure observable
* Prevent uncontrolled retries
* Allow the Supervisor/workflow to respond appropriately

The exact error-handling architecture will be finalized separately.

---

# 53. Error Logging

Errors must be logged.

This includes:

* Tool errors
* Agent errors
* Retry attempts
* Validation failures
* Processing failures
* Supervisor execution failures
* MCP failures
* Other system-level failures

---

# 54. Execution Logging and Observability

Every meaningful part of the system's execution should be logged.

The log should capture the complete analytical lifecycle.

Examples include:

* User request
* Gateway processing
* Dataset processing
* Agent invocation
* Agent inputs
* Agent outputs
* Tool calls
* Tool results
* Supervisor decisions
* Delegation
* Validation
* Retries
* Errors
* Synthesis
* Final result

Conceptually:

```text
User Request
     ↓
Gateway
     ↓
Dataset Processing
     ↓
Supervisor
     ↓
Agent Calls
     ↓
Tool Calls
     ↓
Results
     ↓
Validation
     ↓
Synthesis
     ↓
Final Output
```

Each stage should be observable.

The exact logging technology will be selected later.

---

# 55. Original Data Integrity

The system must never modify the user's original data.

The raw source remains immutable.

Analytical operations should work on derived/internal representations.

```text
Original Data
     │
     ├── Read
     │
     ▼
Internal Representation
     │
     ├── Analysis
     ├── Transformation
     └── Derived Results
```

This protects the original dataset from accidental modification.

---

# 56. Final Output Pipeline

The Supervisor produces a structured analytical result.

It does not directly produce the polished user-facing response.

The pipeline is:

```text
Supervisor
     ↓
Structured Analytical Result
     ↓
Synthesis Agent
     ↓
Structured Answer
     +
Chart Specification / Data
     ↓
Frontend
     ↓
Chat UI
```

---

# 57. Supervisor Output

The Supervisor should return a machine-oriented structured result.

For example:

```json
{
  "status": "complete",
  "task": "average_salary_by_department",
  "result": {
    "Engineering": 125000,
    "HR": 95000,
    "Sales": 87000
  },
  "findings": [
    {
      "finding": "Engineering has the highest average salary",
      "value": 125000
    }
  ],
  "visualization": {
    "recommended": true,
    "type": "bar_chart"
  }
}
```

The exact production schema will be designed later.

---

# 58. Synthesis Agent

The Synthesis Agent receives the Supervisor's structured analytical result.

Its responsibilities include:

* Converting structured results into the final answer format
* Presenting findings clearly
* Applying relevant presentation preferences
* Producing visualization specifications
* Preparing output for the frontend

The Synthesis Agent is responsible for final response formatting, not the Supervisor.

---

# 59. Visualization

Charts should normally be rendered as real interactive/embedded charts in the chat UI.

They should not be generated as static images for normal analytical visualization.

Conceptual flow:

```text
Analysis Result
      ↓
Synthesis / Visualization Layer
      ↓
Chart Specification + Data
      ↓
Frontend
      ↓
Interactive Chart
```

The default system response should provide the structured answer first, followed by the relevant chart.

---

# 60. Application Layer Responsibilities

The Application/Gateway layer owns user-facing interaction.

Responsibilities include:

* User interaction
* Conversation handling
* Intent extraction
* User-facing conversation
* File upload handling
* Chat/workspace management
* UI state
* Passing structured requests to the Supervisor

The Gateway should not become the analytical orchestrator.

---

# 61. Component Ownership Summary

| Responsibility              | Owner                           |
| --------------------------- | ------------------------------- |
| User-facing conversation    | Gateway / Application Layer     |
| Conversational tone         | Gateway / Application Layer     |
| Intent extraction           | Gateway / Application Layer     |
| Agent orchestration         | Supervisor                      |
| Analytical task planning    | Supervisor                      |
| Delegation                  | Supervisor                      |
| Agent coordination          | Supervisor                      |
| Agent result evaluation     | Supervisor                      |
| Completion decision         | Supervisor                      |
| Dataset ingestion           | Data Ingestion / Processing     |
| Metadata extraction         | Metadata System                 |
| Metadata management         | Metadata System                 |
| Analytical State evaluation | Analytical State Agent          |
| Analytical State management | Analytical State System         |
| RAG retrieval               | RAG System / Tool               |
| Tool execution              | Agents / Tools                  |
| Global Memory management    | Memory Manager                  |
| Chat Memory creation        | Background Chat Memory Service  |
| Final response formatting   | Synthesis Agent                 |
| Visualization presentation  | Synthesis / Visualization Layer |
| UI rendering                | Application Layer               |
| Execution logging           | Logging / Observability System  |
| External tool communication | MCP                             |
| Internal tool communication | Native Tool Calling             |
| Analysis recommendation     | Supervisor                      |
| Web-based analysis research | Web Search capability           |

---

# 62. Complete High-Level Flow

The finalized V1 flow is:

```text
                         USER
                           │
                           ▼
                APPLICATION / GATEWAY
                           │
                 ┌─────────┴─────────┐
                 │                   │
            User Prompt          File Upload
                 │                   │
                 │                   ▼
                 │            DATA PROCESSING
                 │                   │
                 │          ┌────────┼────────┐
                 │          │        │        │
                 │          ▼        ▼        ▼
                 │       Metadata  Data     RAG
                 │                Objects
                 │                   │
                 └─────────┬─────────┘
                           ▼
                     SUPERVISOR
                           │
                    Prompt provided?
                     /             \
                   YES              NO
                    │                │
                    │          Global Memory
                    │                │
                    │       Similar analysis?
                    │          /          \
                    │        YES          NO
                    │         │            │
                    │         │       Web Search
                    │         │            │
                    │         └─────┬──────┘
                    │               ▼
                    │       Analysis Recommendations
                    │               │
                    │               ▼
                    │              USER
                    │               │
                    │          Select / Confirm
                    │               │
                    └───────┬───────┘
                            ▼
                       PLAN ANALYSIS
                            │
                            ▼
                       DELEGATE AGENTS
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
          Agent A       Agent B       Agent C
              │             │             │
              └─────────────┼─────────────┘
                            ▼
                       SUPERVISOR
                            │
                       Evaluate Result
                            │
                  ┌─────────┴─────────┐
                  │                   │
               Complete            More Work
                  │                   │
                  │                   └──────► Supervisor
                  │
                  ▼
              FINAL RESULT
                  │
                  ▼
          VALIDATION AGENT
                  │
            ┌─────┴─────┐
            │           │
          PASS         FAIL
            │           │
            │           └──────► SUPERVISOR
            │
            ▼
        SYNTHESIS AGENT
            │
            ▼
      ANSWER + CHART SPEC
            │
            ▼
          CHAT UI
```

---

# 63. Execution Environment

The finalized V1 environment can be represented as:

```text
┌───────────────────────────────────────────────┐
│          USER'S LOCAL SYSTEM                  │
│                                               │
│  ┌─────────────────────────────────────────┐  │
│  │       Data Analyst Application          │  │
│  │                                         │  │
│  │  Application / Gateway                 │  │
│  │          │                              │  │
│  │     Supervisor                          │  │
│  │          │                              │  │
│  │   Specialized Agents                    │  │
│  │          │                              │  │
│  │   Native Internal Tools                 │  │
│  │          │                              │  │
│  │   Dataset Storage                       │  │
│  │   Analytical Knowledge                  │  │
│  │   Memory                                │  │
│  │   Logging                               │  │
│  └─────────────────────────────────────────┘  │
│                                               │
│        ┌──────────────────────────┐           │
│        │      LLM Abstraction     │           │
│        └────────────┬─────────────┘           │
│                     │                         │
│             ┌───────┴────────┐                │
│             ▼                ▼                │
│        Local LLM         API LLM              │
│        (Ollama)       (Cloud Provider)        │
│                                               │
└───────────────────────────────────────────────┘
                       │
             ┌─────────┴─────────┐
             ▼                   ▼
        Web Search          MCP Servers
        (V1)                (External)
```

---

# 64. V1 Architectural Principles

The finalized architecture follows these principles:

### 1. Supervisor-centered orchestration

The Supervisor controls analytical execution and agent coordination.

### 2. Specialized agents

Agents have focused responsibilities rather than becoming general-purpose autonomous systems.

### 3. Controlled communication

V1 agents communicate through the Supervisor.

### 4. Generic datasets

The analytical system works with standardized Dataset/Data Object abstractions rather than directly depending on file formats.

### 5. Immutable source data

Original user data is never modified.

### 6. Separate memory and analytical knowledge

Memory stores user/conversation information.

Analytical Knowledge stores dataset and analytical information.

### 7. Structured state

Important analytical state is stored structurally rather than forcing everything into RAG.

### 8. Controlled RAG

RAG is used as a retrieval mechanism rather than a universal data store.

### 9. Unified LLM abstraction

Agents do not care whether the model runs locally or through an API.

### 10. MCP for external tools

MCP is restricted to external tool communication.

### 11. Native tools for internal systems

Internal capabilities use native tool calling.

### 12. Explicit tool permissions

Each agent receives only the tools it is allowed to use.

### 13. Bounded retries

An agent can retry a failed tool call a maximum of two times.

### 14. Layered validation

Results are evaluated by the Supervisor and the final analytical result can be evaluated by a dedicated Validation Agent.

### 15. Full observability

Meaningful execution steps and failures are logged.

### 16. Human-in-the-loop when necessary

The system normally operates automatically but can pause and ask the user for clarification.

### 17. Context-aware execution

Only relevant context should be provided to each agent.

### 18. Locally installed, deployment-flexible AI

V1 is installed locally, but the LLM can be local or API-based.

### 19. Web Search available in V1

Web Search is an active capability and can be used for appropriate analytical research and analysis recommendations.

### 20. Future cloud migration

The architecture should not hard-code local-only assumptions that prevent a future hosted/cloud version.

---

# 65. V1 vs Future Scope

| Capability                       | V1                       | Future   |
| -------------------------------- | ------------------------ | -------- |
| Locally installed application    | Yes                      | Yes      |
| Local LLM                        | Yes                      | Yes      |
| API/Cloud LLM                    | Yes                      | Yes      |
| Ollama support                   | Yes                      | Yes      |
| Web Search                       | Yes                      | Yes      |
| MCP external tools               | Yes                      | Expanded |
| Excel                            | Yes                      | Expanded |
| Word                             | Yes                      | Expanded |
| PDF                              | Yes                      | Expanded |
| Database sources                 | No                       | Future   |
| Image/document vision processing | No                       | Future   |
| Drag-and-drop upload             | Optional if time permits | Yes      |
| Hosted/cloud application         | No                       | V2       |
| Advanced external data sources   | No                       | Future   |
| Advanced image understanding     | No                       | Future   |

---

# 66. Current Architecture Status

The following areas are now considered finalized at the architectural level:

* User/account/chat relationship
* Dataset ownership
* Dataset lifecycle
* Active/passive datasets
* Generic Dataset/Data Object abstraction
* Excel processing approach
* Word/PDF processing approach
* Analytical Knowledge structure
* Metadata ownership
* Analytical State ownership
* Analytical State Agent
* Memory architecture
* Global Memory Manager
* Chat Memory Service
* Supervisor responsibilities
* Supervisor boundaries
* Supervisor-mediated agent communication
* Analysis recommendation flow
* Global Memory-based recommendations
* Web Search-based recommendations
* MCP boundary
* Native internal tools
* Agent-level tool permissions
* Tool retry policy
* Error handling concept
* Execution logging requirement
* Supervisor result evaluation
* Dedicated Validation Agent
* Human-in-the-loop behavior
* Synthesis pipeline
* Visualization approach
* Local installation model
* Local vs API LLM support
* Web Search availability in V1

---

# 67. Next Architecture Decision

The next item to finalize before defining the V1 agent list and V1 tool list is:

## Agent Task → Agent Execution → Agent Result Contract

This contract should define exactly what the Supervisor sends to an agent and what the agent must return.

The contract should cover:

* Task
* Task ID
* Dataset/Data Object references
* Required context
* Relevant Analytical State
* Relevant Memory
* Available tools
* Tool permissions
* Expected output
* Execution status
* Findings
* Evidence
* Errors
* Retry information
* Execution metadata
* Potential state updates
* Provenance
* Validation information
* Pause/resume state

Once this contract is finalized, it will provide the foundation for defining the **V1 specialized agents and their exact tool permissions**.
