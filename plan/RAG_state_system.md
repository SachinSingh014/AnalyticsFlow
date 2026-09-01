# Analytical Knowledge System

## 1. Overview

The **Analytical Knowledge System** is a dedicated subsystem of the Data Analyst multi-agent platform responsible for maintaining and providing information related to the **analytical work being performed**.

It is intentionally kept separate from the system's **Memory System**.

The Memory System is responsible for remembering the **user and conversation**.

The Analytical Knowledge System is responsible for understanding and preserving the **analysis, datasets, analytical state, findings, supporting knowledge, and other information required to perform and continue analytical work**.

The system combines two major capabilities:

1. **Analytical State**
2. **Knowledge Retrieval / RAG**

These capabilities are exposed to agents through an **Analytical Knowledge Tool**.

---

# 2. Core Concept

The fundamental distinction is:

> **Memory = What should the system remember about the user and conversation?**

> **Analytical Knowledge = What does the system know about the analytical work being performed?**

For example:

### Memory

```text
User prefers monthly revenue analysis.
User prefers charts with supporting metrics.
This conversation is about sales analysis.
The user wants to investigate Q3 revenue decline.
```

### Analytical Knowledge

```text
Dataset: sales_2025.csv

Columns:
date
product
region
revenue
quantity
discount

Current filters:
Region = India
Year = 2025

Known finding:
Q3 revenue declined by 18.4%.

Executed analysis:
Regional revenue analysis

Generated artifact:
regional_revenue_chart
```

These are fundamentally different types of information.

---

# 3. High-Level Architecture

```text
                         DATA ANALYST SYSTEM
                                │
                ┌───────────────┴────────────────┐
                │                                │
                ▼                                ▼
         MEMORY SYSTEM                  ANALYTICAL KNOWLEDGE
                │                                │
        ┌───────┼────────┐              ┌────────┴────────┐
        │       │        │              │                 │
     Global   Chat    Recent       Analytical           RAG
     Memory  Memory   Context         State          Retrieval
        │       │        │              │                 │
        └───────┴────────┘              └────────┬────────┘
                │                                │
                │                                │
                └──────────────┬─────────────────┘
                               ▼
                        Context Assembly
                               │
                               ▼
                         Supervisor / Agents
                               │
                               ▼
                         Analysis / Tools
                               │
                               ▼
                              Results
                               │
                    ┌──────────┴──────────┐
                    ▼                     ▼
             Memory Updates       Analytical State
                                      Updates
```

---

# 4. Analytical Knowledge Components

The Analytical Knowledge System consists of:

```text
Analytical Knowledge System
│
├── Analytical Knowledge Tool
│
├── Knowledge Manager
│
├── Analytical State
│
├── RAG / Knowledge Retrieval
│
├── State Storage
│
├── Knowledge Storage / Index
│
└── Validation & Provenance
```

The agents interact primarily with the **Analytical Knowledge Tool**.

The underlying storage and management mechanisms remain hidden behind the tool interface.

---

# 5. Analytical Knowledge Tool

The **Analytical Knowledge Tool** is the interface through which agents interact with the Analytical Knowledge System.

Agents should not directly access:

* State databases
* Vector databases
* Search indexes
* Knowledge repositories
* Embedding stores
* Internal state-management services

Instead:

```text
Agent
  │
  ▼
Analytical Knowledge Tool
  │
  ▼
Knowledge Manager
  │
  ├── Analytical State
  └── RAG
```

This provides a controlled abstraction between agents and the underlying knowledge infrastructure.

---

# 6. Why the Knowledge Manager Is Behind a Tool

The Knowledge Manager is responsible for managing the underlying analytical knowledge.

However, it should not be exposed to agents as an unrestricted internal service.

Instead:

```text
Agent
  │
  │ Tool Call
  ▼
Analytical Knowledge Tool
  │
  ▼
Knowledge Manager
  │
  ├── Validate request
  ├── Check permissions
  ├── Retrieve information
  ├── Validate state changes
  ├── Resolve data format
  └── Persist changes
```

This provides:

* Controlled access
* Agent-specific permissions
* Consistent interfaces
* Validation
* Auditability
* Storage abstraction
* Future infrastructure flexibility

---

# 7. Analytical State

Analytical State represents the **current state of the analytical workspace**.

It describes what the system currently knows about the work being performed.

It may contain information such as:

```text
Dataset information
Dataset schema
Current analytical objective
Current filters
Selected metrics
Completed analyses
Pending analyses
Known findings
Analysis results
Executed queries
Generated artifacts
Relationships between analyses
Verification status
Current workflow state
```

---

# 8. Example Analytical State

For a sales-analysis workspace:

```text
Analytical State
────────────────────────────────

Workspace:
Sales Analysis

Active Dataset:
sales_2025.csv

Dataset:
Rows: 2,450,000

Schema:
date
product
region
customer_id
revenue
quantity
discount

Current Objective:
Determine the cause of the Q3 revenue decline.

Current Filters:
Region = India
Year = 2025

Selected Metrics:
Revenue
Revenue Growth
Average Order Value

Completed Analyses:
✓ Monthly revenue trend
✓ Regional analysis
✓ Product analysis

Pending Analyses:
□ Discount analysis
□ Customer churn analysis

Known Findings:
Q3 revenue declined by 18.4%.

Generated Artifacts:
revenue_trend_chart
regional_revenue_chart

Verification:
Revenue decline finding = VERIFIED
```

---

# 9. Types of Analytical State

Analytical State can be divided into several categories.

## 9.1 Dataset State

Describes the datasets currently involved in the analysis.

Example:

```text
Dataset ID:
dataset_123

Name:
sales_2025.csv

Source:
User Upload

Rows:
2,450,000

Columns:
date
product
region
revenue
quantity
discount
```

---

## 9.2 Schema State

Contains information about the structure of the data.

Example:

```text
Column:
revenue

Data Type:
decimal

Nullable:
false

Semantic Type:
currency

Description:
Total recognized revenue
```

It can also contain:

* Column descriptions
* Data types
* Relationships
* Primary keys
* Foreign keys
* Missing-value statistics
* Cardinality
* Statistical summaries

---

## 9.3 Objective State

Describes what the current analysis is trying to accomplish.

Example:

```text
Objective:
Determine why Q3 revenue declined.

Status:
In Progress
```

---

## 9.4 Filter State

Stores the active analytical filters.

Example:

```json
{
    "region": "India",
    "year": 2025,
    "quarter": "Q3"
}
```

This allows agents to understand the current analytical scope.

---

## 9.5 Metric State

Stores metrics currently being investigated.

Example:

```text
Revenue
Revenue Growth
Average Order Value
Customer Retention
Discount Rate
```

---

## 9.6 Analysis State

Tracks analyses that have been performed.

Example:

```text
Analysis:
Regional Revenue Analysis

Status:
Completed

Agent:
Regional Analysis Agent

Execution:
query_456

Result:
North region contributed the largest decline.
```

---

## 9.7 Finding State

Stores important analytical findings.

Example:

```text
Finding ID:
finding_123

Claim:
Q3 revenue declined by 18.4%.

Source:
SQL Analyst

Evidence:
Q2 revenue = ₹12.5M
Q3 revenue = ₹10.2M

Query:
query_456

Verification:
VERIFIED

Status:
Active
```

---

## 9.8 Artifact State

Stores references to generated analytical artifacts.

Examples:

```text
Charts
Tables
Reports
Data exports
Statistical outputs
Forecasts
```

Example:

```text
Artifact ID:
artifact_123

Type:
Chart

Description:
Monthly revenue trend

Related Finding:
finding_123

Location:
artifact storage
```

---

# 10. RAG / Knowledge Retrieval

The second major component is **RAG (Retrieval-Augmented Generation)**.

RAG allows agents to retrieve relevant external or stored knowledge when performing analysis.

Potential knowledge sources include:

```text
Data dictionaries
Business definitions
Company documentation
Methodology documents
Uploaded documents
Previous reports
Previous analytical findings
Analysis methodologies
Relevant reference material
```

RAG is a **retrieval mechanism**, not a memory system.

---

# 11. Analytical RAG

The RAG system can provide information such as:

```text
What does "net revenue" mean?

What is the company's definition of revenue?

What is the approved calculation for customer retention?

What does this dataset's "discount" column represent?

What methodology should be used for this statistical test?

Was a similar analysis performed previously?
```

The agent can retrieve relevant information rather than relying only on the LLM's internal knowledge.

---

# 12. Analytical State + RAG

The two components are combined under the Analytical Knowledge System because agents often need both simultaneously.

Example:

User asks:

> "Why did Q3 revenue decline?"

The agent needs:

### Analytical State

```text
Current dataset
Current filters
Current objective
Previous findings
Completed analyses
Current metrics
```

### RAG

```text
Revenue definition
Business rules
Data dictionary
Relevant documentation
Previous relevant reports
```

Together:

```text
              Analytical Knowledge System
                         │
              ┌──────────┴──────────┐
              ▼                     ▼
       Analytical State             RAG
              │                     │
     Current analytical       Relevant knowledge
          context
              │                     │
              └──────────┬──────────┘
                         ▼
                  Agent Context
```

---

# 13. Knowledge Manager

The **Knowledge Manager** is the internal component responsible for coordinating Analytical State and RAG operations.

It acts as the central management layer.

```text
Analytical Knowledge Tool
          │
          ▼
    Knowledge Manager
          │
    ┌─────┴─────┐
    ▼           ▼
 State          RAG
 Management    Retrieval
```

Its responsibilities include:

* Reading analytical state
* Updating analytical state
* Retrieving knowledge
* Validating state changes
* Managing provenance
* Enforcing permissions
* Handling conflicts
* Normalizing state
* Managing indexing/retrieval
* Maintaining consistency

---

# 14. Knowledge Manager Is Not an Analytical Agent

The Knowledge Manager does not perform the actual analysis.

It should not replace:

* SQL Analyst
* Python Analyst
* Statistical Analyst
* Forecasting Agent
* Visualization Agent
* Verification Agent

For example:

### Correct

```text
Agent:
Get the current filters.

Knowledge Tool:
Region = India
Year = 2025
```

### Correct

```text
Agent:
Search for the company's definition of revenue.

Knowledge Tool:
Returns relevant documentation.
```

### Incorrect responsibility

```text
Agent:
Determine whether discounts caused revenue decline.

Knowledge Manager:
Performs the entire analysis.
```

The actual analytical work remains the responsibility of the specialized agents and their execution tools.

---

# 15. Who Writes to Analytical State?

Analytical State can be updated by three major sources:

```text
                 STATE WRITERS
                       │
       ┌───────────────┼────────────────┐
       │               │                │
       ▼               ▼                ▼
   Application       Agents            User
       │               │                │
 System metadata    Findings        Explicit changes
 Dataset info       Results         Filters
 Artifacts          Analysis        Objectives
```

However, state changes should be processed through the Analytical Knowledge system rather than allowing arbitrary direct database writes.

---

# 16. Application as a State Writer

The application can write system-generated information.

Examples:

```text
Dataset uploaded
Dataset registered
File metadata created
Workspace created
Artifact created
User applied a filter
Analysis session started
```

For example:

```text
User uploads:
sales_2025.csv

Application:
     ↓

Knowledge Tool
     ↓

Knowledge Manager
     ↓

Dataset State
```

---

# 17. Agents as State Writers

Agents can propose or submit analytical information.

For example:

```text
SQL Analyst
     │
     ▼
Finding:
Q3 revenue declined by 18.4%
     │
     ▼
Analytical Knowledge Tool
     │
     ▼
Knowledge Manager
     │
     ▼
Analytical State
```

Other agents can contribute:

```text
Data Profiler
→ Dataset metadata

SQL Analyst
→ SQL findings

Python Analyst
→ Analytical results

Statistical Agent
→ Statistical findings

Forecasting Agent
→ Forecast results

Visualization Agent
→ Artifact metadata

Verifier
→ Verification status

Supervisor
→ Objective and workflow state
```

---

# 18. User as a State Writer

Users can explicitly modify analytical state through the application.

Examples:

```text
Apply filter:
Region = Maharashtra

Select metric:
Revenue

Change objective:
Analyze customer churn

Select dataset:
customers_2025.csv
```

The application converts those actions into validated state updates.

---

# 19. State Changes Must Be Validated

Agents should not be able to arbitrarily overwrite analytical state.

The correct flow is:

```text
Agent
  │
  ▼
State Change Request
  │
  ▼
Analytical Knowledge Tool
  │
  ▼
Knowledge Manager
  │
  ├── Validate
  ├── Normalize
  ├── Permission Check
  ├── Conflict Check
  └── Provenance
  │
  ▼
Commit State Change
```

This ensures that analytical state remains reliable.

---

# 20. Provenance

Every important analytical fact should maintain provenance.

For example:

```text
Finding ID:
finding_123

Claim:
Q3 revenue declined by 18.4%.

Created By:
SQL Analyst

Execution:
query_456

Dataset:
sales_2025.csv

Evidence:
Q2 = ₹12.5M
Q3 = ₹10.2M

Created At:
...

Verification:
Verified

Verifier:
Verification Agent
```

This makes the system auditable.

The system should be able to answer:

> **"Where did this finding come from?"**

---

# 21. Handling Conflicting Findings

Multiple agents may produce different results.

Example:

```text
SQL Analyst:
Revenue declined 18.4%.

Python Analyst:
Revenue declined 21.7%.
```

The system should not simply overwrite the previous value.

Instead:

```text
Finding A
Revenue decline = 18.4%
Source = SQL Analyst

Finding B
Revenue decline = 21.7%
Source = Python Analyst

Status:
CONFLICTING
```

The Verification Agent or Supervisor can then investigate the discrepancy.

This allows the Analytical Knowledge System to preserve the analytical history instead of silently losing information.

---

# 22. Knowledge Retrieval Flow

An agent may request information through the tool.

Example:

```text
Agent
  │
  ▼
Analytical Knowledge Tool
  │
  ▼
Knowledge Manager
  │
  ▼
Determine request type
  │
  ├── State request
  │
  └── Knowledge retrieval request
```

For RAG:

```text
Agent Query
    │
    ▼
Knowledge Retrieval
    │
    ├── Search
    ├── Filter by metadata
    ├── Rank results
    └── Return relevant knowledge
    │
    ▼
Agent
```

---

# 23. State Retrieval Flow

For analytical state:

```text
Agent
  │
  ▼
Analytical Knowledge Tool
  │
  ▼
Knowledge Manager
  │
  ▼
State Store
  │
  ▼
Relevant State
  │
  ▼
Agent
```

The system should preferably return only the relevant state instead of unnecessarily returning the entire workspace.

---

# 24. Agents Should Request Specific Knowledge

Instead of:

```text
Give me everything you know.
```

agents should make targeted requests.

Examples:

```text
Get current dataset schema.

Get active filters.

Get previous findings related to revenue.

Get previous analyses related to Q3.

Search knowledge for the definition of net revenue.

Get artifacts associated with finding_123.
```

This keeps context efficient and reduces unnecessary token usage.

---

# 25. Agent Permissions

Different agents may receive different permissions.

Example:

| Agent               | Read State | Search RAG |      Update State | Store Findings |
| ------------------- | ---------: | ---------: | ----------------: | -------------: |
| Supervisor          |        Yes |        Yes |               Yes |            Yes |
| Data Profiler       |        Yes |        Yes |               Yes |            Yes |
| SQL Analyst         |        Yes |        Yes |           Limited |            Yes |
| Python Analyst      |        Yes |        Yes |           Limited |            Yes |
| Statistical Agent   |        Yes |        Yes |           Limited |            Yes |
| Visualization Agent |        Yes |    Limited |           Limited |             No |
| Forecasting Agent   |        Yes |        Yes |           Limited |            Yes |
| Verification Agent  |        Yes |        Yes | Verification Only |            Yes |

The exact permissions will be finalized later.

The important principle is:

> **Agents should receive only the Analytical Knowledge capabilities they need.**

---

# 26. Storage Architecture

Analytical State and RAG should belong to the same subsystem but do not need to use the same physical storage technology.

Conceptually:

```text
          Analytical Knowledge System
                     │
          ┌──────────┴──────────┐
          │                     │
          ▼                     ▼
 Structured State          Knowledge Retrieval
          │                     │
          ▼                     ▼
 Relational/Structured      Search / Vector
       Storage                 Index
```

Analytical State is primarily structured information.

RAG is primarily retrieval-oriented information.

This separation allows each component to use the most appropriate storage technology.

---

# 27. Do Not Put Everything in a Vector Database

Not all analytical information should become embeddings.

For example:

### Good structured state

```text
Current Region:
India

Current Year:
2025

Current Dataset:
sales_2025

Revenue:
₹10.2M
```

This should be stored as structured data.

### Good RAG content

```text
Revenue definition documentation
Business methodology
Data dictionary explanation
Company policy document
Previous analytical report
```

These are appropriate for knowledge retrieval.

---

# 28. Analytical Findings Can Use Both Systems

Analytical findings are special.

A finding can exist as structured state:

```text
finding_id
claim
source
dataset
evidence
verification_status
timestamp
```

while also being indexed for retrieval.

This allows the system to answer:

> "Have we previously discovered anything related to Q3 revenue?"

through RAG/search while retaining authoritative structured metadata.

Conceptually:

```text
Finding
  │
  ├── Structured State
  │
  └── Search/RAG Index
```

---

# 29. Context Building

The Analytical Knowledge System can supply information to the Context Assembly process.

For example:

```text
User Request
      │
      ▼
Context Assembly
      │
      ├── Global Memory
      ├── Chat Memory
      ├── Recent Conversation Context
      │
      ├── Analytical State
      └── RAG Knowledge
      │
      ▼
Agent Context
```

The system should retrieve only the information relevant to the current task.

---

# 30. Example End-to-End Workflow

User asks:

> "Investigate whether discounts caused the Q3 revenue decline."

### Step 1 — Supervisor

Determines the required work:

```text
Objective:
Determine whether discounts contributed to Q3 revenue decline.
```

### Step 2 — Knowledge Tool

Supervisor retrieves:

```text
Current dataset
Current filters
Previous revenue findings
Relevant business definitions
```

### Step 3 — Analysis Agent

The Discount Analysis Agent receives the relevant context.

### Step 4 — SQL/Python Execution

The agent performs the actual analysis.

### Step 5 — Result

The agent determines:

```text
Higher discounts were associated with lower net revenue
during Q3.
```

### Step 6 — Knowledge Tool

The agent submits the finding.

```text
store_finding(...)
```

### Step 7 — Knowledge Manager

Validates:

```text
Source
Dataset
Evidence
Query
Permissions
```

### Step 8 — State Update

The finding becomes part of Analytical State.

### Step 9 — Verification

The Verification Agent independently checks the finding.

### Step 10 — Final State

```text
Finding:
Discounts increased during Q3.

Finding:
Higher discounts contributed to lower net revenue.

Verification:
VERIFIED
```

---

# 31. Analytical Knowledge Lifecycle

The overall lifecycle is:

```text
                 INPUT
                   │
                   ▼
           Knowledge / Data
                   │
                   ▼
        Analytical Knowledge
             Processing
                   │
          ┌────────┴────────┐
          ▼                 ▼
      State Store        RAG Index
          │                 │
          └────────┬────────┘
                   ▼
              Retrieval
                   │
                   ▼
                 Agent
                   │
                   ▼
               Analysis
                   │
                   ▼
                Result
                   │
                   ▼
              Validation
                   │
                   ▼
            State Update
                   │
                   ▼
             New Knowledge
```

This makes the Analytical Knowledge System continuously evolve throughout an analysis.

---

# 32. Analytical Knowledge vs Memory

The distinction should remain explicit.

| System               | Scope                | Main Purpose                                 |
| -------------------- | -------------------- | -------------------------------------------- |
| Global Memory        | User account         | Remember user-level information              |
| Chat Memory          | Individual chat      | Remember important conversation information  |
| Recent Context       | Current conversation | Preserve immediate conversational continuity |
| Analytical Knowledge | Analytical workspace | Maintain knowledge about the analytical work |

Example:

```text
Global Memory:
User prefers monthly revenue analysis.

Chat Memory:
User wants to investigate Q3 revenue decline.

Recent Context:
"Now break the decline down by region."

Analytical Knowledge:
Q3 revenue declined 18.4%.
```

---

# 33. Analytical Knowledge vs RAG

RAG is part of the Analytical Knowledge System but is not synonymous with it.

```text
Analytical Knowledge
│
├── Analytical State
│
└── RAG
```

Analytical State answers:

> **"What is currently happening in this analysis?"**

RAG answers:

> **"What relevant knowledge can we retrieve?"**

Together they provide the analytical context required by agents.

---

# 34. Core Design Principles

The Analytical Knowledge System should follow these principles:

### 1. Separation of concerns

Keep analytical knowledge separate from user/conversation memory.

### 2. Controlled access

Agents interact through the Analytical Knowledge Tool.

### 3. Structured state

Important analytical state should be stored as structured data.

### 4. Retrieval-based knowledge

External/reference knowledge should be retrieved when relevant.

### 5. Provenance

Important findings should retain their source and supporting evidence.

### 6. Validation

Agent-generated state changes should be validated before being committed.

### 7. Least privilege

Agents should receive only the permissions they need.

### 8. Context efficiency

Agents should retrieve relevant information rather than receiving the entire analytical workspace.

### 9. Audibility

The system should be able to trace important findings back to their source.

### 10. Infrastructure abstraction

Agents should not depend directly on specific databases, vector stores, or search engines.

---

# 35. Final Architecture

The current finalized concept is:

```text
                     ANALYTICAL KNOWLEDGE SYSTEM
                                  │
                                  │
                    ┌─────────────┴─────────────┐
                    │                           │
                    ▼                           ▼
             Knowledge Manager           Knowledge Storage
                    │                           │
                    │                 ┌─────────┴─────────┐
                    │                 │                   │
                    │                 ▼                   ▼
                    │          Analytical State          RAG
                    │
                    ▼
          Analytical Knowledge Tool
                    │
       ┌────────────┼────────────┐
       │            │            │
       ▼            ▼            ▼
   Supervisor    Analysts     Verifier
       │            │            │
       └────────────┼────────────┘
                    ▼
             Analysis Execution
                    │
                    ▼
                  Results
                    │
                    ▼
            Knowledge Tool
                    │
                    ▼
            Analytical State
```

---

# 36. Finalized Requirements

The following decisions are currently finalized:

* Analytical State and RAG will be grouped into one **Analytical Knowledge System**.
* Analytical Knowledge will remain separate from the three-layer Memory System.
* The Analytical Knowledge System will contain:

  * Analytical State
  * RAG / Knowledge Retrieval
  * Knowledge Manager
  * Analytical Knowledge Tool
* Agents will interact with Analytical Knowledge through the **Analytical Knowledge Tool**.
* Agents will not directly access the underlying state database or RAG infrastructure.
* The Knowledge Manager will handle the underlying state and knowledge operations.
* Analytical State will represent the current analytical workspace and analysis.
* RAG will provide relevant retrievable knowledge.
* Analytical State will primarily use structured storage.
* RAG will use appropriate search/retrieval infrastructure.
* Important findings can exist in structured state and also be indexed for retrieval.
* Agents can read relevant analytical knowledge.
* Agents can propose/write analytical information through the tool.
* Application-level operations can also update state.
* Users can explicitly change analytical state through the application.
* State changes must be validated before being committed.
* Important findings should maintain provenance.
* Conflicting findings should be preserved and resolved rather than silently overwritten.
* Different agents can have different Analytical Knowledge permissions.
* The Knowledge Manager does not perform the actual analysis.
* Actual analysis remains the responsibility of specialized analytical agents and execution tools.

---

# 37. Core Principle

> **The Analytical Knowledge System is the system's source of context about the analytical work itself.**

It maintains:

```text
What data are we working with?
What does the data look like?
What are we trying to determine?
What filters are active?
What analyses have been performed?
What have we discovered?
What evidence supports those findings?
What artifacts have been generated?
What relevant external knowledge exists?
What still needs to be investigated?
```

The agents access this information through a controlled **Analytical Knowledge Tool**, allowing the system to maintain a reliable, auditable, and continuously evolving representation of the analytical workspace.
