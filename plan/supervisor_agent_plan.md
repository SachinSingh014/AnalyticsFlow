# Supervisor Agent

## Architecture, Responsibilities, Boundaries & Execution Model

---

# 1. Overview

The Supervisor Agent is the central orchestration component of the Data Analyst Multi-Agent System.

Its purpose is **not** to perform every task itself.

Instead, the Supervisor is responsible for deciding:

> **What needs to be done, which agent or tool should do it, what context they need, whether their result is valid, whether additional work is required, and when the analytical task is complete.**

The Supervisor therefore acts as the **orchestrator of the analytical workflow**.

The architecture intentionally separates the Supervisor from:

* User-facing conversation
* Memory management
* Metadata management
* Analytical State management
* Data ingestion
* Tool implementation
* Final response formatting

This prevents the Supervisor from becoming an overly large "god agent."

---

# 2. Core Principle

The central design principle is:

> **The Supervisor decides what needs to happen, delegates the work, evaluates what comes back, and decides whether the analytical task is complete.**

It does **not** own the surrounding application responsibilities.

Conceptually:

```text
                         SUPERVISOR
                              │
             ┌────────────────┼────────────────┐
             │                │                │
          PLAN             DELEGATE         EVALUATE
             │                │                │
             └────────────────┼────────────────┘
                              │
                         COMPLETE?
                         /       \
                       YES        NO
                        │          │
                        ▼          ▼
                     Finish    Continue
```

---

# 3. Separation of Responsibilities

The system follows a strict separation of concerns.

| Responsibility               | Owner                           |
| ---------------------------- | ------------------------------- |
| User-facing conversation     | Gateway / Application Layer     |
| User conversational tone     | Gateway / Application Layer     |
| Intent extraction            | Gateway / Application Layer     |
| Analytical orchestration     | **Supervisor Agent**            |
| Analytical task planning     | **Supervisor Agent**            |
| Delegation                   | **Supervisor Agent**            |
| Agent coordination           | **Supervisor Agent**            |
| Agent result evaluation      | **Supervisor Agent**            |
| Completion decision          | **Supervisor Agent**            |
| Dataset ingestion            | Data Ingestion Pipeline         |
| Dataset parsing              | Data Processing Layer           |
| Metadata extraction          | Data Processing Layer           |
| Metadata management          | Metadata Manager                |
| Analytical State maintenance | **Supervisor (via JSON Tool)**  |
| RAG retrieval                | RAG System / Tools              |
| Tool execution               | Tools / Tool-capable agents     |
| Chat Memory creation         | Background Memory System        |
| Global Memory extraction     | Memory Manager                  |
| Final response formatting    | Synthesis Agent                 |
| Visualization presentation   | Synthesis / Visualization Layer |
| User interface               | Application Layer               |

The Supervisor can interact with all of these systems when necessary, but it does not own their responsibilities.

---

# 4. What the Supervisor Receives

The Supervisor should not receive an unprocessed conversational message and be responsible for understanding everything about the user.

The Gateway / Application Layer should first process the user's message.

For example, the user says:

```text
"Can you compare the average salary of each department
and show me a chart?"
```

The Gateway can convert this into an analytical request such as:

```json
{
  "intent": "data_analysis",
  "task": "compare average salary by department",
  "requested_output": "bar_chart"
}
```

The Supervisor then begins its work from this structured analytical request.

---

# 5. Gateway → Supervisor Boundary

The Gateway / Application Layer is responsible for:

* Understanding conversational intent
* Handling greetings
* Handling simple conversational questions
* Handling conversational tone
* Identifying whether the request is analytical
* Extracting the analytical request
* Separating memory-related instructions from analysis instructions

For example:

```text
User:

"What's the average salary, and remember to always show
me bar charts."
```

The Gateway identifies two separate operations:

```text
Conversation Request
        │
        ├── Analytical Request
        │      └── Calculate average salary
        │
        └── Memory Request
               └── Remember preference for bar charts
```

The analytical request goes to the Supervisor.

The memory request goes to the Memory Manager / background memory system.

---

# 6. Supervisor's Core Responsibilities

The Supervisor has six primary responsibilities:

1. Understand the analytical request
2. Build an execution plan
3. Select and delegate to specialized agents/tools
4. Provide appropriate context
5. Evaluate agent/tool results
6. Determine whether the task is complete

These responsibilities define the core of the Supervisor.

---

# 7. Responsibility 1 — Understand the Analytical Request

The Supervisor receives an already-structured analytical request.

It must determine the actual analytical objective.

For example:

```text
Task:
Compare average salary by department.
```

The Supervisor should identify:

```text
Objective:
    Compare salary averages across departments

Required metric:
    Average

Grouping:
    Department

Required field:
    Salary

Potential output:
    Comparison / visualization
```

The Supervisor does not need to handle the conversational language used to express the request.

---

# 8. Responsibility 2 — Build an Execution Plan

The Supervisor must determine the steps necessary to solve the analytical request.

For a simple task:

```text
User Request
      ↓
Find relevant dataset
      ↓
Find required fields
      ↓
Calculate average
      ↓
Return result
```

For a more complex task:

```text
User Request
      ↓
Identify relevant datasets
      ↓
Identify relevant data objects
      ↓
Validate required fields
      ↓
Perform calculations
      ↓
Perform statistical analysis
      ↓
Compare results
      ↓
Evaluate findings
      ↓
Determine visualization
      ↓
Return structured result
```

The Supervisor creates this execution plan dynamically according to the complexity of the request.

---

# 9. Dynamic Planning

The system should not require every user request to follow the same fixed pipeline.

A simple request might require:

```text
1 agent
```

A moderately complex request might require:

```text
2–4 agents
```

A highly complex request might require:

```text
multiple agents
multiple stages
multiple tool calls
```

Therefore:

> **The Supervisor should dynamically construct the execution workflow based on the analytical request.**

This supports the production-grade goal of the system.

---

# 10. Example — Simple Task

User:

```text
What is the average salary?
```

Possible plan:

```text
Supervisor
    ↓
Identify dataset
    ↓
Identify salary field
    ↓
Data Analysis Agent
    ↓
Return average
    ↓
Evaluate
    ↓
Complete
```

There is no reason to invoke several agents if one analytical operation is sufficient.

---

# 11. Example — Complex Task

User:

```text
Compare average salary and attrition across departments
and determine whether there appears to be a relationship.
```

The Supervisor might create:

```text
Step 1:
Identify relevant datasets.

Step 2:
Identify salary, attrition and department fields.

Step 3:
Validate the data.

Step 4:
Calculate average salary by department.

Step 5:
Calculate attrition by department.

Step 6:
Compare the metrics.

Step 7:
Perform appropriate statistical analysis.

Step 8:
Evaluate whether the results support a relationship.

Step 9:
Prepare structured findings.

Step 10:
Determine whether a visualization is appropriate.
```

The Supervisor does not necessarily perform these operations itself.

It coordinates them.

---

# 12. Responsibility 3 — Agent and Tool Selection

The Supervisor determines which specialized component should perform each step.

Conceptually:

```text
                     SUPERVISOR
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
    Data Agent       Statistical       RAG System
                       Agent
```

The exact final list of agents and tools will be designed separately.

The important architectural rule is:

> **The Supervisor decides which capability is required; the specialized component performs the actual work.**

---

# 13. Delegation

The Supervisor should delegate tasks with clearly defined inputs.

For example:

```json
{
  "task": "calculate_average_salary_by_department",
  "dataset_id": "dataset_123",
  "data_object_id": "employees",
  "fields": [
    "department",
    "salary"
  ],
  "filters": []
}
```

The receiving agent performs the operation and returns a structured result.

---

# 14. Responsibility 4 — Context Management

The Supervisor should provide agents with **only the context they need**.

It should not blindly send:

```text
Entire dataset
+
Entire chat history
+
Entire global memory
+
Entire analytical state
+
Entire RAG database
```

to every agent.

That would unnecessarily consume context and could eventually cause context-window problems.

Instead, the Supervisor should construct targeted context.

---

# 15. Sources of Context

The Supervisor may retrieve relevant information from:

```text
Analytical Knowledge System
│
├── Dataset Metadata
├── Analytical State
└── RAG Results

Memory
│
├── Global Memory
├── Chat Memory
└── Recent Message Context
```

It should select the relevant portions.

---

# 16. Example of Context Selection

Suppose the task is:

```text
Compare average salary by department.
```

The Data Analysis Agent might only need:

```text
Dataset:
    employees.xlsx

Data Object:
    Employees

Fields:
    department
    salary

Current analytical filter:
    full-time employees
```

There is no reason to provide unrelated information such as:

```text
Unrelated PDF policy
Unrelated sheet
Old analysis
Unrelated user preferences
```

---

# 17. Metadata Access

The Supervisor can query Metadata when it needs information about datasets.

For example:

```text
Supervisor:
Which dataset contains salary information?
```

Metadata can return:

```text
employees.xlsx
Sheet:
Employees

Column:
salary

Type:
numeric
```

The Supervisor then passes the relevant information to the appropriate agent.

The Supervisor does not create basic metadata.

---

# 18. Analytical State Access

The Supervisor can read the current Analytical State to understand the current analytical context.

For example:

```text
Analytical State:

Objective:
    Compare salary by department

Relevant dataset:
    employees.xlsx

Filter:
    Full-time employees
```

The Supervisor uses this information when planning the next step.

However:

> **The Analytical State is not an agent; it is a strictly typed JSON object (The Whiteboard).**

The Supervisor is the sole editor of this state.

---

# 19. Analytical State (The JSON Whiteboard)

Instead of relying on a dedicated, non-deterministic "State Agent" that might hallucinate or corrupt data, the state is managed via a strict JSON object.

This ensures:
- Zero-latency updates.
- Immunity to context bloat (via fixed slots and overwriting keys).
- Perfect synchronization across the orchestrator and delegate agents.

When the Supervisor determines the state needs updating, it calls a native tool:

```text
Supervisor
    ↓
update_analytical_state(key, value)
    ↓
JSON State Updated
```

---

# 20. Strict Role Enforcements for State

Because state corruption can cause downstream Python code to fail, access controls are rigid:

- **Supervisor (Read/Write)**: Has exclusive access to the `update_analytical_state` tool.
- **Sub-Agents (Read-Only)**: The current JSON is injected into their prompt as context. They cannot overwrite the Whiteboard directly.
- **Gateway Agent (Reset)**: When a new analytical request begins, it triggers `clear_state()` to wipe the JSON object to nulls.

For example, when a Code Executor finds an answer:

```text
Code Executor returns $5.2M
      ↓
Supervisor evaluates it
      ↓
Supervisor calls update_analytical_state("established_facts", ["Q3 revenue is $5.2M"])
```

This prevents the state from infinitely bloating with raw pandas tracebacks.

---

# 21. Supervisor and RAG

The Supervisor should determine when RAG is useful.

For a structured data question:

```text
What is the average salary?
```

the appropriate route may be:

```text
Structured Data Analysis
```

RAG is unnecessary.

For:

```text
What does the company policy say about sick leave?
```

the Supervisor may route the task to:

```text
RAG System
```

For a hybrid question:

```text
What is the average salary of employees covered
by the remote-work policy?
```

the Supervisor may need to coordinate:

```text
Structured Data Analysis
        +
RAG Retrieval
```

Therefore:

> **The Supervisor decides when retrieval and structured analysis need to work together.**

---

# 22. Supervisor and MCP

MCP is used in this architecture as the standardized mechanism for tool calling.

Conceptually:

```text
                 SUPERVISOR
                     │
                MCP Interface
                     │
        ┌────────────┼────────────┐
        ▼            ▼            ▼
    Data Tools    RAG Tools   Knowledge Tools
```

The Supervisor does not need to understand the internal implementation of every tool.

It needs to understand:

```text
Tool name
Tool purpose
Required inputs
Allowed parameters
Expected output
Potential errors
```

The tool performs the actual operation.

---

# 23. MCP Does Not Replace the Supervisor

MCP and the Supervisor have different purposes.

### MCP

Provides a standardized interface for tool interaction.

### Supervisor

Decides:

```text
Which tool should be used?
Why should it be used?
When should it be used?
What should happen after the tool returns?
```

Therefore:

```text
Supervisor
     ↓
Decision
     ↓
MCP Tool Call
     ↓
Tool Execution
     ↓
Result
     ↓
Supervisor Evaluation
```

---

# 24. Responsibility 5 — Evaluate Results

The Supervisor must evaluate outputs returned by agents and tools.

It should not assume:

> "The agent returned something, therefore the task is complete."

Instead:

```text
Agent Result
     ↓
Supervisor
     ↓
Validate
     ↓
Does it answer the requested subtask?
     ↓
Is the result complete?
     ↓
Is additional work required?
```

---

# 25. Example — Successful Result

Agent returns:

```text
Average salary:
₹72,000
```

Supervisor checks:

```text
Was overall average requested?
    YES

Was salary field correctly identified?
    YES

Was calculation completed?
    YES

Are there unresolved issues?
    NO

→ Result accepted
```

---

# 26. Example — Failed Result

Agent returns:

```text
Unable to calculate average salary because
the salary column contains invalid values.
```

Supervisor evaluates:

```text
Task complete?
    NO

Reason:
    Data quality issue

Required next step:
    Validate / clean the data

→ Delegate additional work
```

The Supervisor may then call an appropriate data-processing or validation capability.

---

# 27. Responsibility 6 — Completion Decision

The Supervisor must explicitly determine when the analytical task is complete.

The core execution loop is:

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
  │
  ├── YES → Finish
  │
  └── NO → Plan next step
```

This loop is the core of the Supervisor's orchestration behavior.

---

# 28. Iterative Execution

A complex task may require several cycles.

For example:

```text
Supervisor
    ↓
Data Analysis Agent
    ↓
Result
    ↓
Supervisor evaluates
    ↓
Additional analysis required
    ↓
Statistical Agent
    ↓
Result
    ↓
Supervisor evaluates
    ↓
Visualization required
    ↓
Visualization capability
    ↓
Result
    ↓
Supervisor evaluates
    ↓
Complete
```

The Supervisor therefore acts as the controller of the analytical workflow.

---

# 29. Production Safety Controls

Because the Supervisor can potentially execute multiple steps, its execution loop should eventually have explicit limits.

The architecture should support controls such as:

```text
Maximum iterations
Maximum agent calls
Maximum tool calls
Execution timeout
Token budget
Retry limits
Failure threshold
```

These prevent situations where the Supervisor enters an uncontrolled loop.

For example:

```text
Agent A
  ↓
Supervisor
  ↓
Agent B
  ↓
Supervisor
  ↓
Agent A
  ↓
Supervisor
  ↓
Agent B
  ↓
...
```

A production system must have mechanisms to stop such behavior.

---

# 30. Supervisor Should Not Handle User Conversation

The Supervisor should not be responsible for:

```text
Greetings
Small talk
Politeness
Conversational tone
UI interactions
```

For example:

```text
User:
"Hey, how are you?"
```

This should normally be handled by the Gateway / Application Layer.

The Supervisor should not waste analytical orchestration resources on a non-analytical conversation.

---

# 31. Supervisor Should Not Manage Chat Memory

Chat Memory should be managed outside the Supervisor execution loop.

The Supervisor can **read** Chat Memory.

It should not be responsible for:

```text
Summarizing every conversation turn
Maintaining long-term chat summaries
Persisting chat memory
Deciding memory lifecycle
```

Instead:

```text
Chat
 │
 └── Background Memory Process
          ↓
      Chat Memory
```

The Supervisor can then retrieve relevant memory when needed.

---

# 32. Supervisor Should Not Manage Global Memory

Global Memory is also separate.

For example:

```text
User:
"Remember that I prefer bar charts."
```

The Gateway / application layer identifies this as a memory operation.

Then:

```text
Background Memory Manager
        ↓
Extract preference
        ↓
Global Memory
```

The Supervisor simply reads relevant global memory when it helps execute the analytical task.

---

# 33. Supervisor Should Not Manage Metadata

Metadata creation is handled by the data ingestion and processing architecture.

The Supervisor can query:

```text
Which datasets exist?
Which sheets exist?
Which fields exist?
What are their detected types?
```

But it does not perform basic metadata extraction.

---

# 34. Supervisor Should Not Directly Modify Data

The Supervisor should never arbitrarily alter the user's original dataset.

If an operation is needed, it should call an appropriate controlled capability.

For example:

```text
Supervisor
    ↓
Data Processing Tool
    ↓
Operation
```

The original user-provided data remains protected as the source of truth.

---

# 35. Supervisor Should Not Format the Final Answer

The Supervisor should return structured analytical output rather than polished user-facing prose.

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

This is a machine-oriented result.

---

# 36. Synthesis Agent

The Synthesis Agent receives the Supervisor's structured result.

It is responsible for producing what the user actually sees.

For example:

```text
Supervisor Output
        ↓
Synthesis Agent
        ↓
Markdown
Tables
Charts
Explanation
Natural Language
        ↓
User
```

The Synthesis Agent can also consider relevant user preferences from Global Memory.

For example:

```text
Global Memory:
User prefers bar charts.
```

The Synthesis Agent can use that when formatting the final response.

---

# 37. Supervisor → Synthesis Flow

The complete flow is:

```text
USER
 │
 ▼
GATEWAY / APP
 │
 ▼
STRUCTURED ANALYTICAL REQUEST
 │
 ▼
SUPERVISOR
 │
 ├── Read relevant context
 ├── Build plan
 ├── Delegate
 ├── Evaluate
 ├── Iterate if required
 │
 ▼
STRUCTURED ANALYTICAL RESULT
 │
 ▼
SYNTHESIS AGENT
 │
 ▼
FINAL USER RESPONSE
```

---

# 38. Complete System Interaction

The overall architecture can be visualized as:

```text
                             USER
                               │
                               ▼
                       GATEWAY / APP LAYER
                               │
                  ┌────────────┴────────────┐
                  │                         │
                  ▼                         ▼
        Analytical Request            Memory Request
                  │                         │
                  ▼                         ▼
            SUPERVISOR               MEMORY MANAGER
                  │                         │
       ┌──────────┼──────────┐              ▼
       │          │          │       Global / Chat Memory
       ▼          ▼          ▼
    Metadata    State       RAG
       │          │          │
       │          ▼          │
       │    State Agent      │
       │                     │
       └──────────┬──────────┘
                  │
                  ▼
           Specialized Agents
                  │
                  ▼
              MCP Tools
                  │
                  ▼
              Tool Results
                  │
                  ▼
             SUPERVISOR
                  │
            ┌─────┴─────┐
            │           │
        Complete      Continue
            │           │
            │           └────→ Additional execution
            │
            ▼
      STRUCTURED RESULT
            │
            ▼
      SYNTHESIS AGENT
            │
            ▼
      FINAL USER RESPONSE
```

---

# 39. Supervisor's Relationship With Analytical Knowledge

The Supervisor interacts with the Analytical Knowledge System rather than owning it.

```text
                ANALYTICAL KNOWLEDGE SYSTEM
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
      Metadata       Analytical State   RAG Results
          ▲                ▲                ▲
          │                │                │
          │                │                │
          └──────────── SUPERVISOR ─────────┘
```

The Supervisor:

* Reads Metadata
* Reads Analytical State
* Requests RAG when necessary
* Uses retrieved RAG Results
* Sends findings to the appropriate state-management pathway

But it does not become the owner of those systems.

---

# 40. Supervisor as Orchestration Layer

The Supervisor can therefore be thought of as a **control layer**.

```text
                  SUPERVISOR
                       │
       ┌───────────────┼────────────────┐
       │               │                │
     PLAN           DELEGATE          EVALUATE
       │               │                │
       └───────────────┼────────────────┘
                       │
                    CONTROL
                       │
       ┌───────────────┼────────────────┐
       ▼               ▼                ▼
    Agents           Tools          Knowledge
```

It coordinates these components without absorbing their responsibilities.

---

# 41. Supervisor's Internal Decision Model

Conceptually, every execution cycle follows:

```text
1. What is the current objective?
2. What information is already available?
3. What information is missing?
4. What operation is required?
5. Which agent/tool is best suited for it?
6. What context does it need?
7. What result should it return?
8. Is the result valid?
9. Does the result satisfy the current step?
10. Does the overall task require additional work?
11. If complete, what structured result should be returned?
```

This becomes the fundamental reasoning loop of the Supervisor.

---

# 42. Supervisor Does Not Need to Know Everything

The Supervisor should not contain the implementation details of every capability.

For example, it does not need to know exactly how a Python execution environment calculates a mean.

It needs to know:

```text
Capability:
    Execute analytical computation

Inputs:
    Dataset reference
    Fields
    Operation

Output:
    Structured result
```

This makes specialized components replaceable.

---

# 43. Modularity

This architecture allows individual components to evolve independently.

For example:

```text
Data Analyst Agent
      ↓
Can be upgraded without changing Supervisor logic
```

or:

```text
RAG implementation
      ↓
Can be replaced without redesigning the Supervisor
```

or:

```text
Visualization system
      ↓
Can be upgraded without changing the analytical planning layer
```

The Supervisor interacts through defined interfaces rather than tightly coupled implementations.

---

# 44. Error Handling

The Supervisor must account for failures from agents and tools.

Possible errors include:

```text
Agent failure
Tool failure
Invalid input
Missing dataset
Missing column
Data quality issue
Timeout
Malformed response
Insufficient information
Conflicting results
```

The Supervisor should evaluate the failure and determine the appropriate next step.

For example:

```text
Tool failure
    ↓
Retry?
    ├── YES → Retry
    └── NO
          ↓
Alternative tool/agent?
          ├── YES → Delegate
          └── NO → Return structured failure
```

The exact retry/error policy will be designed later.

---

# 45. Conflicting Agent Results

The Supervisor must also be capable of handling disagreement.

For example:

```text
Agent A:
Average salary = ₹72,000

Agent B:
Average salary = ₹75,000
```

The Supervisor should not blindly select one.

It may:

```text
Investigate input differences
        ↓
Check dataset/filters
        ↓
Re-run calculation
        ↓
Determine correct result
```

This is another reason the Supervisor needs result-evaluation capabilities.

---

# 46. Supervisor and Visualization

The Supervisor does not necessarily render the chart.

Instead, it determines whether the analytical result would benefit from visualization.

For example:

```json
{
  "visualization": {
    "recommended": true,
    "type": "bar_chart",
    "x": "department",
    "y": "average_salary"
  }
}
```

The Synthesis / Visualization layer can then produce the actual chart representation for the chat interface.

This keeps analytical orchestration separate from presentation.

---

# 47. Final Supervisor Output Contract

The Supervisor should ultimately return a structured result containing information such as:

```text
status
task
execution_summary
results
findings
assumptions
warnings
visualization_requirements
sources/references
state_updates
errors
```

A simplified example:

```json
{
  "status": "complete",

  "task": {
    "type": "comparison",
    "description": "Compare average salary by department"
  },

  "results": {
    "Engineering": 125000,
    "HR": 95000,
    "Sales": 87000
  },

  "findings": [
    "Engineering has the highest average salary."
  ],

  "warnings": [],

  "visualization": {
    "recommended": true,
    "type": "bar_chart"
  }
}
```

The exact schema will be designed later.

---

# 48. What the Supervisor Owns

The Supervisor owns:

```text
✓ Analytical orchestration
✓ Task decomposition
✓ Execution planning
✓ Agent selection
✓ Tool selection
✓ Delegation
✓ Context selection
✓ Agent coordination
✓ Result evaluation
✓ Completion decisions
✓ Iterative execution
✓ Handling analytical failures
✓ Producing structured analytical output
```

---

# 49. What the Supervisor Does Not Own

The Supervisor does not own:

```text
✗ User conversation
✗ UI
✗ Chat memory creation
✗ Global memory creation
✗ Metadata creation
✗ Metadata persistence
✗ Analytical State persistence
✗ Raw data modification
✗ Data ingestion
✗ Parser implementation
✗ RAG implementation
✗ Tool implementation
✗ Final response formatting
✗ Final presentation
```

---

# 50. Final Architecture

The finalized Supervisor architecture is:

```text
                              USER
                                │
                                ▼
                        GATEWAY / APP LAYER
                                │
                                ▼
                    STRUCTURED ANALYTICAL REQUEST
                                │
                                ▼
                       ┌──────────────────┐
                       │    SUPERVISOR    │
                       │      AGENT       │
                       └──────────────────┘
                                │
             ┌──────────────────┼──────────────────┐
             │                  │                  │
             ▼                  ▼                  ▼
       READ CONTEXT           PLAN             SELECT
             │                  │            AGENTS / TOOLS
             │                  │                  │
             └──────────────────┼──────────────────┘
                                │
                                ▼
                         DELEGATE TASKS
                                │
                                ▼
                     SPECIALIZED AGENTS / TOOLS
                                │
                                ▼
                          RESULTS RETURN
                                │
                                ▼
                       SUPERVISOR EVALUATES
                                │
                         ┌──────┴──────┐
                         │             │
                     COMPLETE       INCOMPLETE
                         │             │
                         │             ▼
                         │       NEXT EXECUTION
                         │
                         ▼
                  STRUCTURED RESULT
                         │
                         ▼
                  SYNTHESIS AGENT
                         │
                         ▼
                  FINAL USER RESPONSE
```

---

# 51. Final Definition

The finalized definition of the Supervisor Agent is:

> **The Supervisor Agent is the central analytical orchestrator responsible for interpreting an already-structured analytical request, planning the required execution, selecting and coordinating specialized agents and tools, providing them with appropriate context, evaluating their outputs, determining whether additional work is required, handling analytical execution failures, and producing a structured analytical result for the Synthesis Agent.**

Its defining principle is:

> **The Supervisor orchestrates the work; specialized components perform the work; dedicated systems manage their own responsibilities; and the Synthesis Agent communicates the final result to the user.**

This separation is a foundational architectural rule for the production-grade Data Analyst Multi-Agent System.
