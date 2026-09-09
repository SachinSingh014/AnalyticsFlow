# Analytical Knowledge System

## Metadata, Analytical State, RAG & Responsibility Boundaries

---

## 1. Purpose

The purpose of this document is to establish a clear architectural boundary between:

1. Dataset Metadata
2. Analytical State
3. RAG Results
4. Raw/Structured Data
5. Analysis Results
6. Memory

The primary goal is to prevent overlapping responsibilities and duplicated information.

The system should have a clear answer to:

> **What information belongs where, who creates it, who is allowed to modify it, and how long it should remain relevant?**

This boundary will be used when designing the final `Dataset` and `DataObject` models.

---

# 2. Analytical Knowledge System

A key architectural decision is that **Analytical Knowledge is not simply another type of stored knowledge**.

Instead:

> **Analytical Knowledge System is a complete subsystem that maintains the information required by agents to understand and perform analysis on the user's data.**

The Analytical Knowledge System consists of three major components:

```text
                    ANALYTICAL KNOWLEDGE SYSTEM
                              │
             ┌────────────────┼────────────────┐
             │                │                │
             ▼                ▼                ▼
       Dataset Metadata   Analytical State   RAG Results
```

Therefore:

```text
Analytical Knowledge System
│
├── Dataset Metadata
├── Analytical State
└── RAG Results
```

These components have different responsibilities and should not be treated as interchangeable.

---

# 3. The Core Boundary

The simplest way to distinguish the components is by the question they answer.

| Component        | Core Question                                          |
| ---------------- | ------------------------------------------------------ |
| Dataset Metadata | What is this data?                                     |
| Analytical State | What are we currently doing with this data?            |
| RAG Results      | What relevant information was retrieved?               |
| Raw Data         | What did the user actually provide?                    |
| Analysis Result  | What did the analysis produce?                         |
| Memory           | What should be remembered about the conversation/user? |

---

# 4. Dataset Metadata

## 4.1 Definition

Dataset Metadata contains **descriptive, structural, and relatively stable facts about a dataset and its internal objects**.

It answers:

> **"What is this dataset?"**

Metadata should primarily consist of information that can be determined through deterministic processing.

---

## 4.2 Examples

For:

```text
employees.xlsx
```

metadata could contain:

```text
Dataset:
    employees.xlsx

Type:
    Excel

Sheets:
    Employees
    Departments

Employees:
    12,540 rows
    14 columns

Columns:
    employee_id
    name
    salary
    department_id
    joining_date
```

Column metadata:

```text
salary:
    type: numeric
    nullable: yes

joining_date:
    type: date

employee_id:
    type: string
```

Other metadata can include:

```text
Dataset ID
Dataset name
Original filename
File type
File size
Upload timestamp
Number of sheets
Sheet names
Number of rows
Number of columns
Column names
Detected data types
Storage references
Data Object IDs
Dataset status
```

---

# 5. What Does NOT Belong in Metadata?

Metadata should not become a place for conversational or analytical reasoning.

The following should not normally be stored as metadata:

```text
"The user is currently analyzing salary."

"The user wants to compare departments."

"The user is interested in employee attrition."

"The current objective is to calculate average salary."
```

These are analytical/conversational concepts and belong in Analytical State or Memory depending on their nature.

Similarly:

```text
"Engineering has the highest average salary."
```

is an analysis result, not basic metadata.

---

# 6. Analytical State

## 6.1 Definition

Analytical State represents the **current analytical context of the conversation**.

It answers:

> **"What are we currently doing with this data?"**

Unlike metadata, Analytical State is dynamic.

It changes as the user's analysis evolves.

---

# 7. Example of Analytical State Evolution

### Initial request

User:

> Compare average salary between departments.

State:

```text
Objective:
    Compare average salary by department

Dataset:
    employees.xlsx

Data Object:
    Employees

Relevant Fields:
    salary
    department
```

---

### User adds a filter

User:

> Now only consider full-time employees.

State becomes:

```text
Objective:
    Compare average salary by department

Dataset:
    employees.xlsx

Relevant Fields:
    salary
    department

Filter:
    employment_type = full_time
```

---

### User changes direction

User:

> Forget salary. Now analyze attendance.

The state should evolve:

```text
Objective:
    Analyze attendance

Relevant Dataset:
    employees.xlsx

Relevant Data Object:
    Attendance
```

The old salary-analysis context should no longer dominate the active state.

---

# 8. Analytical State Should Remain Focused

Analytical State should not become a permanent historical record of everything that happened during a chat.

It should contain the information necessary to understand the **current analytical task**.

Historical information can remain available through:

* Chat messages
* Chat Memory
* Analysis Results
* Dataset knowledge

The state itself should remain focused and manageable.

---

# 9. RAG

## 9.1 RAG Is a Retrieval Mechanism

RAG should not be considered another storage category equivalent to Metadata or Analytical State.

RAG primarily answers:

> **"Where can relevant information be retrieved from?"**

The system can use RAG to retrieve information from stored documents and other knowledge sources.

Therefore:

```text
RAG ≠ Analytical Knowledge System
```

Instead:

```text
Analytical Knowledge System
│
├── Dataset Metadata
├── Analytical State
└── RAG Results
```

where RAG is the mechanism that produces the RAG Results.

---

# 10. RAG Results

RAG Results are the **relevant pieces of information retrieved through the RAG mechanism**.

For example:

User:

> What does the leave policy say about sick leave?

The system may perform:

```text
User Question
      ↓
RAG
      ↓
Relevant document sections
      ↓
RAG Results
```

A result could reference:

```text
Document:
    HR_Policy.pdf

Page:
    12

Relevant Section:
    Sick Leave Policy
```

The result should retain enough information to identify its source.

---

# 11. RAG Should Not Mean "All Unstructured Data"

A PDF should not automatically be treated as one giant RAG document.

For example:

```text
HR_Policy.pdf
│
├── Employee policy explanation
├── Salary table
├── Leave policy
└── Department statistics
```

The system can process these differently:

```text
Employee policy explanation
        ↓
       RAG

Salary table
        ↓
Structured Data Object

Leave policy
        ↓
       RAG

Department statistics
        ↓
Structured Data Object
```

Therefore:

> **The system should extract structured information from unstructured documents whenever possible.**

RAG should be used where retrieval of textual/unstructured knowledge is appropriate.

---

# 12. RAG Can Retrieve Analytical Knowledge

RAG does not have to retrieve only raw document chunks.

For example, the system may have derived knowledge:

```text
Employees.department_id
appears to correspond to
Departments.department_id
```

If this information is stored in a retrievable knowledge representation, agents may retrieve it when planning analysis.

Therefore:

> **RAG is a retrieval layer, not a category of knowledge itself.**

---

# 13. Raw Data

Raw Data is the actual source material supplied by the user.

For example:

```text
employees.xlsx
```

or:

```text
employee_policy.pdf
```

Raw data is the source of truth and should not be modified by the analytical system.

The system may create representations of it, but it should not silently modify the user's original data.

---

# 14. Analysis Results

Analysis Results are outputs produced by executing an analysis.

Example:

```text
Engineering:
    ₹75,000 average salary

HR:
    ₹62,000

Sales:
    ₹58,000
```

This should not automatically become permanent Analytical Knowledge.

Initially, it should be treated as an **analysis result associated with the relevant chat, analytical state, and dataset**.

---

# 15. Promoting Results to Knowledge

An analysis result can potentially become durable knowledge when there is a reason to preserve it.

For example:

User:

> Remember that Engineering has the highest average salary.

Conceptually:

```text
Raw Data
   ↓
Analysis
   ↓
Analysis Result
   ↓
User explicitly wants to preserve it
   ↓
Potential durable knowledge
```

This should not happen automatically for every analysis result.

---

# 16. Memory Is Separate

Memory remains separate from the Analytical Knowledge System.

The architecture already defines multiple levels of conversational memory:

```text
ACCOUNT
│
├── Global Memory
│
└── CHATS
    │
    ├── Chat Memory
    └── Recent Message Context
```

Analytical State is therefore **not another form of chat memory**.

The distinction is:

### Memory

Information about the user/conversation that should be remembered.

### Analytical State

Information required to understand the **current analytical task**.

---

# 17. Final Analytical Knowledge Architecture

The final architecture is:

```text
                 ANALYTICAL KNOWLEDGE SYSTEM
                            │
          ┌─────────────────┼─────────────────┐
          │                 │                 │
          ▼                 ▼                 ▼
      METADATA        ANALYTICAL STATE     RAG RESULTS
          │                 │                 │
          │                 │                 │
          ▼                 ▼                 ▼
      What is the       What are we       What relevant
       data?            doing now?        knowledge was
                                            retrieved?
```

---

# 18. Physical Storage vs Logical Responsibility

An important architectural decision is:

> **These logical components do not necessarily require separate physical databases.**

For example, the same application database can contain:

```text
Dataset records
Data Object records
Metadata
Relationships
Analytical State
References to RAG information
```

The important distinction is **logical responsibility**, not necessarily separate infrastructure.

Therefore, we do not need to introduce another independent "Analytical Knowledge Database" just because the system is called the Analytical Knowledge System.

---

# 19. Recommended Storage Relationship

Conceptually:

```text
Application / Data Storage
│
├── Dataset
├── Data Objects
├── Raw Data References
├── Dataset Metadata
├── Relationships
└── Analytical State References
```

And the RAG layer can maintain:

```text
RAG Storage / Index
│
├── Documents
├── Chunks
├── Embeddings
├── Indexes
└── References back to Dataset/Data Objects
```

For example:

```text
RAG Chunk
    ↓
Dataset ID
    ↓
Data Object ID
    ↓
Document/Page/Section
```

This allows the system to trace a retrieved result back to its original source.

---

# 20. Data Lifecycle

The Analytical Knowledge System must also respect dataset lifecycle.

The system has:

```text
ACTIVE DATASET
PASSIVE DATASET
PERMANENTLY DELETED DATASET
```

---

## 20.1 Active Dataset

Active datasets can participate in normal analysis.

Their associated information can include:

```text
Raw Dataset
Data Objects
Metadata
Analytical Knowledge
RAG References/Content
```

---

## 20.2 Passive Dataset

When the user says not to use a dataset:

```text
ACTIVE
   ↓
PASSIVE
```

The data can remain stored, but it should not normally participate in active analysis.

Its:

```text
Raw Data
Metadata
Data Objects
RAG Content
Dataset-specific knowledge
```

can remain available for future reactivation.

---

## 20.3 Permanent Deletion

If the user manually deletes a dataset:

```text
DATASET
   ↓
PERMANENT DELETE
```

the associated dataset-specific representations should be removed according to the system's retention policy.

This includes, as applicable:

```text
Original file
Data Objects
Metadata
Dataset-specific Analytical Knowledge
RAG content
RAG index references
```

---

# 21. Who Writes Metadata?

The Metadata Manager should **not be an LLM agent**.

Metadata is primarily generated through deterministic processing.

The flow is:

```text
FILE
  ↓
INGESTION PIPELINE
  ↓
PARSER / PROFILER / DETECTORS
  ↓
METADATA MANAGER
  ↓
DATASET METADATA
```

For example:

```text
Excel Parser
    ↓
Sheet count
Column names
Rows
Columns
Cell types
    ↓
Metadata Manager
```

There is no reason to use an LLM for straightforward facts such as:

```text
Number of columns = 14
Number of rows = 12,540
Column type = numeric
```

---

# 22. Metadata Manager

The Metadata Manager is a **service/manager**, not an autonomous agent.

Its responsibilities include:

* Accept metadata generated by the ingestion pipeline
* Validate metadata
* Normalize metadata
* Persist metadata
* Update metadata when appropriate
* Retrieve metadata for agents
* Maintain metadata consistency

It should not perform open-ended reasoning.

---

# 23. Can Agents Contribute Information Related to Metadata?

Yes, but through controlled interfaces.

A specialized agent may discover something such as:

```text
employee_id appears to be unique
```

or:

```text
department_id appears to correspond to
Departments.department_id
```

However, these are more analytical/derived observations than basic file metadata.

They should go through controlled knowledge-management mechanisms rather than allowing agents to directly manipulate database records.

---

# 24. Who Writes Analytical State?

Analytical State is different because it requires reasoning.

The recommended architecture is to introduce a dedicated:

> **Analytical State Agent**

Its responsibility is to maintain the current analytical state.

---

# 25. Analytical State Agent

The Analytical State Agent is an actual **reasoning agent**.

Its responsibility is:

> **Determine whether newly discovered information is relevant and important enough to affect the current Analytical State, and maintain the state accordingly.**

It is not responsible for deciding the overall system task.

That remains the Supervisor Agent's responsibility.

---

# 26. Supervisor vs Analytical State Agent

These two agents have different responsibilities.

## Supervisor Agent

The Supervisor answers:

> **"What should the system do?"**

Responsibilities include:

* Understand user intent
* Plan analysis
* Delegate work
* Select specialized agents
* Coordinate agents
* Combine results
* Decide which tools to use

---

## Analytical State Agent

The Analytical State Agent answers:

> **"What information should define the current analytical context?"**

Responsibilities include:

* Evaluate state candidates
* Determine relevance
* Determine importance
* Update Analytical State
* Detect conflicting state
* Remove or replace stale state
* Keep state focused

---

# 27. State Candidate Flow

Specialized agents should not directly modify persistent Analytical State.

Instead:

```text
Specialized Agent
        ↓
Finding / State Candidate
        ↓
Analytical State Agent
        ↓
Evaluate
        │
   ┌────┴────┐
   │         │
Relevant   Not Relevant
   │         │
   ▼         ▼
Update      Ignore
State
```

For example:

```text
Analysis Agent:

"15% of salary values are missing."
```

The Analytical State Agent evaluates:

```text
Current analysis:
Compare average salary by department

Does missing salary affect the analysis?
    YES
```

Then it may add:

```text
Important Data Consideration:
    salary contains 15% missing values
```

---

# 28. Example of a Non-Relevant Finding

Suppose an agent discovers:

```text
The workbook contains a hidden sheet named Sheet4.
```

The State Agent can determine:

```text
Is this useful information?
    Possibly

Does it affect the current analysis?
    No

Action:
    Do not add to Analytical State
```

The information may still be represented in metadata or other dataset knowledge.

---

# 29. Analytical State Agent as a Gatekeeper

The Analytical State Agent therefore acts as a **gatekeeper**.

Whenever an agent discovers something that might influence the current analysis:

```text
Finding
   ↓
State Candidate
   ↓
Analytical State Agent
   ↓
Relevance Evaluation
   ↓
Update / Reject / Ignore
```

This prevents Analytical State from becoming a dumping ground.

---

# 30. Agents Should Not Directly Modify State

Avoid:

```text
Agent A ─────→ Database
Agent B ─────→ Database
Agent C ─────→ Database
Agent D ─────→ Database
```

Instead:

```text
Agent
  ↓
State Candidate
  ↓
Analytical State Agent
  ↓
Controlled State Update
  ↓
Persistence
```

This provides:

* Validation
* Consistency
* Centralized reasoning
* Easier debugging
* Better observability
* Less state corruption
* Clear ownership
* Reduced coupling

---

# 31. Controlled Interface

Specialized agents should interact with the Analytical State Agent through a controlled interface/tool.

Conceptually:

```text
report_state_candidate(...)
```

An agent can report:

```text
Finding:
    15% of salary values are missing.

Potential impact:
    May affect average salary calculation.
```

The Analytical State Agent then evaluates it.

Possible outcomes:

```text
ACCEPT
IGNORE
REJECT
UPDATE EXISTING STATE
REMOVE STALE STATE
```

---

# 32. Integration With MCP

Since MCP is being used in the system for tool calling, the State Agent can expose controlled functionality through tools/interfaces.

Conceptually:

```text
Specialized Agent
       ↓
MCP Tool
       ↓
Analytical State Agent
       ↓
State Evaluation
       ↓
State Manager / Persistence Layer
```

MCP provides the standardized tool-calling interface.

It does not replace the reasoning responsibility of the Analytical State Agent.

---

# 33. Important Distinction: Agent vs Manager

The final architecture should distinguish between **reasoning components** and **persistence/control components**.

### Metadata Manager

```text
NOT AN AGENT
```

It performs deterministic metadata management.

### Analytical State Agent

```text
IS AN AGENT
```

It performs reasoning about the relevance and importance of analytical information.

A persistence layer may still exist underneath the State Agent to actually save the approved state.

---

# 34. Final Responsibility Architecture

```text
                         USER
                          │
                          ▼
                  SUPERVISOR AGENT
                          │
             ┌────────────┼────────────┐
             │            │            │
             ▼            ▼            ▼
       Analysis Agents  Knowledge    RAG Tools
                          Tools
             │
             │ Findings
             ▼
                  ANALYTICAL STATE AGENT
                          │
                    ┌─────┴─────┐
                    │           │
                 Relevant    Not Relevant
                    │           │
                    ▼           ▼
              Update State     Ignore
```

For data ingestion:

```text
                         USER FILE
                             │
                             ▼
                    DATA INGESTION PIPELINE
                             │
                 ┌───────────┼───────────┐
                 ▼           ▼           ▼
               Parser     Profiler    Detector
                 │           │           │
                 └───────────┼───────────┘
                             ▼
                     METADATA MANAGER
                             │
                             ▼
                       DATASET METADATA
```

---

# 35. Complete Analytical Knowledge Architecture

The complete architecture can therefore be represented as:

```text
                    ANALYTICAL KNOWLEDGE SYSTEM
                               │
              ┌────────────────┼────────────────┐
              │                │                │
              ▼                ▼                ▼
          METADATA       ANALYTICAL STATE    RAG RESULTS
              │                │                │
              ▲                ▲                ▲
              │                │                │
       Metadata Manager   State Agent        RAG System
              ▲                ▲
              │                │
       Ingestion/Data      Supervisor +
        Processing        Analysis Agents
```

---

# 36. Complete Data/Reasoning Flow

```text
                         USER
                           │
                           ▼
                    FILE / QUESTION
                           │
             ┌─────────────┴─────────────┐
             │                           │
             ▼                           ▼
      DATA INGESTION                SUPERVISOR
             │                           │
             ▼                           ▼
      PARSER / PROFILER           ANALYSIS AGENTS
             │                           │
             ▼                           │
      METADATA MANAGER                  │
             │                           │
             ▼                           │
      DATASET METADATA                  │
                                         │
                                         ▼
                                      FINDINGS
                                         │
                                         ▼
                              ANALYTICAL STATE AGENT
                                         │
                              ┌──────────┴──────────┐
                              ▼                     ▼
                         Update State              Ignore
                              │
                              ▼
                       ANALYTICAL STATE


                    RAG SYSTEM
                         │
                         ▼
                    RAG RESULTS
```

All three components then form:

```text
                ANALYTICAL KNOWLEDGE SYSTEM
```

---

# 37. Final Rules

The following rules are considered finalized.

### Rule 1

**Analytical Knowledge System is a system/subsystem, not a single type of knowledge.**

It consists of:

```text
Dataset Metadata
Analytical State
RAG Results
```

---

### Rule 2

**Metadata is primarily deterministic.**

The ingestion and processing pipeline discovers it.

---

### Rule 3

**Metadata Manager is not an agent.**

It validates, manages, and persists metadata.

---

### Rule 4

**Analytical State is dynamic.**

It represents the current analytical context.

---

### Rule 5

**Analytical State Agent is an actual reasoning agent.**

It determines whether information discovered by other agents should affect the current Analytical State.

---

### Rule 6

**Specialized agents should not directly modify persistent Analytical State.**

They submit findings/state candidates to the Analytical State Agent.

---

### Rule 7

**Supervisor remains the primary orchestrator.**

It decides:

```text
What should we do?
Which agent should do it?
Which tools should be used?
How should the results be combined?
```

The State Agent decides:

```text
What should remain part of the current analytical context?
```

---

### Rule 8

**RAG is a retrieval mechanism, not the entire knowledge system.**

RAG produces RAG Results that can be used by agents.

---

### Rule 9

**Raw Data remains the source of truth.**

The system creates representations of the data but does not modify the user's original data.

---

### Rule 10

**Analysis Results are separate from Analytical State.**

Results do not automatically become permanent knowledge.

---

### Rule 11

**Memory remains separate from the Analytical Knowledge System.**

Memory concerns user/chat continuity, while Analytical State concerns the current analytical task.

---

# 38. Final Mental Model

The entire architecture can be remembered with these questions:

```text
"What is this?"
        ↓
    METADATA


"What do we currently need to know/do?"
        ↓
    ANALYTICAL STATE


"What relevant information can we retrieve?"
        ↓
    RAG RESULTS


"What did the analysis produce?"
        ↓
    ANALYSIS RESULT


"What should we remember about the user/conversation?"
        ↓
    MEMORY
```

And the overall container for the first three is:

```text
            ANALYTICAL KNOWLEDGE SYSTEM
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
     Metadata      Analytical      RAG Results
                    State
```

This boundary should be treated as the foundation for the next architectural step: **designing the actual Dataset and Data Object models without duplicating responsibilities across Metadata, Analytical State, RAG, and Memory.**
