# Memory Architecture

## Production-Grade Data Analyst Multi-Agent System

---

# 1. Overview

The Data Analyst Multi-Agent System will contain a dedicated **Memory System** responsible for preserving useful information across interactions.

The purpose of the Memory System is to prevent the system from treating every conversation as completely independent and to allow it to maintain useful context without continuously sending the entire conversation history to the LLM.

The Memory System is separate from:

* Analytical Knowledge System
* Metadata
* Analytical State
* RAG
* Dataset Storage
* Supervisor Agent

The system will primarily contain two persistent memory scopes:

```text
Memory System
│
├── Global Memory
│
└── Chat Memory
```

In addition, the system will maintain a **Recent Message Context**, which is short-term conversational context rather than a separate persistent memory system.

Therefore:

```text
Memory
│
├── Global Memory
├── Chat Memory
└── Recent Message Context
```

The three serve different purposes.

---

# 2. Core Design Principle

The central principle of the Memory System is:

> **Agents and application components may identify information that could be useful to remember, but dedicated memory components are responsible for deciding how that information should be represented, stored, updated, consolidated, and removed.**

This prevents individual agents from arbitrarily writing information into persistent memory.

The Supervisor is therefore primarily a **consumer of memory**, not the owner of memory.

---

# 3. Why Memory Needs to Be Separate

The system already contains several forms of persistent or semi-persistent information.

Without strict boundaries, they can easily overlap.

For example:

```text
Global Memory
    "User prefers bar charts."

Chat Memory
    "The user is currently analyzing employee salary data."

Analytical State
    "Current task is comparing salary by department."

Metadata
    "salary is a numeric column in Employees.xlsx."

RAG
    "Company policy document states..."
```

These are all useful pieces of information, but they serve completely different purposes.

Therefore, the architecture must maintain strict boundaries between them.

---

# 4. Global Memory

## Definition

Global Memory represents information about the user that should remain useful **across different chats**.

It belongs to the user's account/workspace rather than to one specific chat.

Conceptually:

```text
User Account
│
├── Chat A
├── Chat B
├── Chat C
│
└── Global Memory
```

A piece of information stored in Global Memory may therefore be available when the user starts a new chat.

---

# 5. Examples of Global Memory

Examples include:

```text
User prefers bar charts when appropriate.

User prefers concise explanations.

User prefers results to include percentages.

User prefers analytical results to be presented with tables.

User usually wants visualizations for comparisons.
```

The exact categories will be defined later.

The important characteristic is:

> The information is expected to remain useful beyond the current conversation.

---

# 6. Global Memory Is Not Conversation History

Global Memory should not become a copy of the user's conversations.

For example, if the user says:

```text
"What is the average salary?"
```

that should not automatically become:

```text
Global Memory:
User asked about average salary.
```

That is merely a conversation event.

Instead, Global Memory should contain information that has continuing value.

For example:

```text
User prefers salary comparisons by department.
```

could potentially be useful beyond the current chat.

---

# 7. Global Memory Requires Interpretation

Unlike Metadata, Global Memory cannot always be generated through deterministic extraction.

Consider:

> "Show me a bar chart."

This does not necessarily mean:

```text
User prefers bar charts.
```

It may simply be a request for the current analysis.

Now consider:

> "From now on, whenever possible, use bar charts."

This clearly indicates a persistent preference.

The system therefore needs a component capable of understanding the meaning and intent of the information.

That is why Global Memory has a dedicated **Memory Manager**.

---

# 8. Memory Manager

The Memory Manager is responsible for managing Global Memory.

It can be implemented as a focused LLM-based agent/component whose responsibility is specifically memory management.

Its job is not to perform data analysis.

Its job is to determine:

```text
Should this information be remembered?
What type of memory is it?
How should it be stored?
Does an existing memory already represent it?
Should an existing memory be updated?
Does it conflict with existing memory?
Should an existing memory be removed?
```

---

# 9. Memory Manager Responsibilities

The Global Memory Manager is responsible for:

### 9.1 Memory Candidate Evaluation

Determine whether information is actually worth remembering.

### 9.2 Memory Extraction

Extract the meaningful information from a message or event.

### 9.3 Memory Classification

Determine what kind of memory it represents.

For example:

```text
Preference
Communication preference
Workflow preference
Long-term instruction
User-specific fact
```

The exact taxonomy can be finalized later.

### 9.4 Deduplication

Determine whether the memory already exists.

### 9.5 Memory Updating

Modify existing memory when the user changes their preference or information.

### 9.6 Conflict Resolution

Resolve contradictions between old and new memory.

### 9.7 Memory Consolidation

Combine redundant memories into a cleaner representation.

### 9.8 Memory Deletion

Remove memory when it is no longer valid or when the user requests deletion.

---

# 10. Global Memory Flow

The preferred architecture is:

```text
                         USER MESSAGE
                              │
                              ▼
                       GATEWAY / APP
                              │
                   ┌──────────┴──────────┐
                   │                     │
                   ▼                     ▼
            Analytical Request      Memory Candidate
                   │                     │
                   ▼                     ▼
              SUPERVISOR           MEMORY MANAGER
                                         │
                                  Evaluate Candidate
                                         │
                              ┌──────────┴──────────┐
                              │                     │
                           Remember              Ignore
                              │
                              ▼
                        GLOBAL MEMORY
```

The Memory Manager therefore acts as the **gatekeeper** for Global Memory.

---

# 11. Memory Candidates

A memory candidate can originate from several places.

Possible sources include:

```text
User
 │
 └── Explicit memory request

Gateway / Application Layer
 │
 └── Detects memory-related instruction

Analytical Agent
 │
 └── Identifies potentially useful user preference

Supervisor
 │
 └── Identifies potentially relevant long-term information

Background Processes
 │
 └── Identify useful long-term information
```

However, these components should not directly modify Global Memory.

Instead:

```text
Source
   │
   ▼
Memory Candidate
   │
   ▼
Memory Manager
   │
   ├── Store
   ├── Update
   ├── Consolidate
   └── Reject
```

---

# 12. Explicit Memory Requests

Explicit user requests should receive high priority.

For example:

> "Remember that I prefer bar charts."

The flow becomes:

```text
User
  ↓
Gateway
  ↓
Explicit Memory Request
  ↓
Memory Manager
  ↓
Validate / Represent
  ↓
Global Memory
```

The Memory Manager still determines the correct representation and checks for conflicts, but explicit user intent should not be treated the same way as a casual statement.

---

# 13. Example — Global Memory Creation

User says:

```text
"From now on, use bar charts whenever they make sense."
```

The Memory Manager may extract:

```json
{
  "type": "preference",
  "content": "User prefers bar charts when appropriate.",
  "scope": "global"
}
```

This can then be stored as Global Memory.

---

# 14. Example — No Global Memory

User says:

```text
"Show me a bar chart for this."
```

The system should not automatically assume:

```text
User permanently prefers bar charts.
```

The instruction may only apply to the current task.

Therefore:

```text
Current request
    ≠
Global preference
```

This distinction is important for memory quality.

---

# 15. Updating Global Memory

Suppose Global Memory contains:

```text
User prefers bar charts.
```

Later the user says:

```text
"I prefer line charts for time-series data."
```

The system should not blindly create:

```text
Memory 1:
User prefers bar charts.

Memory 2:
User prefers line charts.
```

Instead, the Memory Manager can recognize that the new information is more specific.

The resulting memory could conceptually become:

```text
User prefers bar charts for general comparisons
and line charts for time-series data.
```

The exact storage representation can be decided later.

---

# 16. Memory Conflict Resolution

Suppose the user says:

```text
"I don't want bar charts anymore."
```

The Memory Manager should identify that this conflicts with an existing preference.

Instead of keeping both:

```text
User prefers bar charts.
User does not want bar charts.
```

the manager should update or remove the outdated memory.

Conceptually:

```text
Old Memory
     ↓
Conflict detected
     ↓
New user instruction
     ↓
Memory Manager
     ↓
Update / Replace
```

---

# 17. Structured Global Memory

Global Memory should preferably be represented using structured objects rather than one giant text summary.

Example:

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

This makes memory easier to:

* Search
* Retrieve
* Update
* Delete
* Rank
* Audit
* Consolidate

---

# 18. Chat Memory

Chat Memory has a different purpose.

Chat Memory represents the important information from a **specific conversation**.

The architecture is:

```text
User Account
│
├── Chat A
│    └── Chat Memory A
│
├── Chat B
│    └── Chat Memory B
│
└── Chat C
     └── Chat Memory C
```

Chat Memory belongs to the chat rather than globally to the user.

---

# 19. Purpose of Chat Memory

Chat Memory exists to preserve important context when the conversation becomes long.

For example:

```text
Message 1
Message 2
Message 3
...
Message 200
```

Passing all 200 messages to every LLM call would be inefficient and could eventually exceed the context window.

Instead, the system can maintain a compressed representation:

```text
CHAT MEMORY

Current objective:
Compare salary by department.

Important decisions:
...

Relevant datasets:
...

Important findings:
...

User instructions relevant to this chat:
...
```

This allows the system to preserve useful information without continuously carrying the entire conversation history.

---

# 20. Who Maintains Chat Memory?

Chat Memory should be maintained by a **Background Chat Memory Service**.

It does not necessarily need to be a fully autonomous agent.

Instead, it can be:

```text
Background Service
        +
LLM summarization / extraction
```

Its responsibility is constrained to:

```text
Conversation compression
Important information extraction
Chat summary maintenance
Chat context preservation
```

---

# 21. Chat Memory Flow

```text
                         CHAT HISTORY
                              │
                              ▼
                 BACKGROUND MEMORY SERVICE
                              │
                              ▼
                    MEMORY EXTRACTION
                              │
                              ▼
                        CHAT MEMORY
```

This process can happen asynchronously.

The Supervisor does not need to wait for every memory update before continuing the analytical workflow.

---

# 22. When Chat Memory Can Be Updated

Chat Memory can be updated based on events such as:

```text
A certain number of messages
Context becoming large
Important analytical milestone
Major decision in the conversation
Natural conversation checkpoint
Periodic background processing
```

The exact trigger mechanism can be finalized during implementation.

---

# 23. Chat Memory Is Not a Transcript

Chat Memory should not simply copy every message.

For example:

```text
User:
"What is the average salary?"

Assistant:
"The average salary is ₹72,000."

User:
"Okay."

User:
"Now compare departments."
```

There is little value in storing every conversational filler.

Instead, Chat Memory should preserve meaningful information:

```text
The user is analyzing salary data.
The current analysis has progressed from overall salary
to departmental comparison.
```

---

# 24. Recent Message Context

The system will also maintain a short-term context containing the most recent messages.

Conceptually:

```text
CHAT CONTEXT
│
├── Recent Messages
│
└── Chat Memory
```

These are different.

### Recent Messages

Contain the latest conversation directly.

### Chat Memory

Contains compressed information from the broader conversation.

Therefore:

```text
Recent Messages
    =
Short-term conversational context

Chat Memory
    =
Longer-term compressed chat context
```

---

# 25. Why Both Are Necessary

Suppose the user has a 300-message conversation.

The system might use:

```text
Recent 5–6 messages
        +
Chat Memory
        +
Relevant Global Memory
```

rather than:

```text
All 300 messages
```

This provides both:

* Immediate conversational continuity
* Long-term conversation continuity

while controlling context size.

---

# 26. Complete Memory Architecture

The complete memory system becomes:

```text
                           MEMORY SYSTEM
                                │
              ┌─────────────────┴─────────────────┐
              │                                   │
              ▼                                   ▼
        GLOBAL MEMORY                         CHAT MEMORY
              │                                   │
              ▼                                   ▼
      MEMORY MANAGER                     BACKGROUND MEMORY
          AGENT                               SERVICE
              ▲                                   ▲
              │                                   │
       Memory Candidates                    Chat History
              ▲
              │
      ┌───────┼────────┐
      │       │        │
     User   Agents   System
```

Recent message context exists alongside these:

```text
Chat
│
├── Recent Messages
└── Chat Memory
```

---

# 27. Supervisor's Relationship With Memory

The Supervisor should primarily **read** memory.

It should not become the memory owner.

The relationship is:

```text
                         SUPERVISOR
                              │
                              │ READ
                              ▼
                           MEMORY
```

Not:

```text
Supervisor
   │
   ├── Write memory
   ├── Update memory
   ├── Delete memory
   ├── Summarize memory
   └── Maintain memory
```

This maintains the Supervisor's clean orchestration responsibility.

---

# 28. Supervisor Reading Global Memory

Suppose the user starts a new chat:

```text
User:
"Analyze this dataset."
```

The Supervisor may need relevant Global Memory.

For example:

```text
Global Memory:
User prefers concise explanations.
User prefers bar charts for comparisons.
```

The relevant memory can be retrieved and passed to the appropriate components.

---

# 29. Memory Retrieval Should Be Relevant

The system should not send the entire Global Memory to every agent.

Instead:

```text
User Request
     ↓
Memory Retrieval
     ↓
Relevant Memories
     ↓
Required Component
```

For example:

```text
User:
"Compare salaries."

Relevant:
User prefers bar charts.

Irrelevant:
User prefers concise explanations.
```

Both may eventually be relevant at different stages, but the system should retrieve context intelligently rather than blindly sending everything.

---

# 30. Global Memory Retrieval

Conceptually:

```text
                    GLOBAL MEMORY
                         │
                         ▼
                  MEMORY RETRIEVAL
                         │
                  Relevant Memories
                         │
             ┌───────────┼───────────┐
             ▼           ▼           ▼
        Supervisor    Synthesis    Other Agent
```

The retrieval mechanism can later use:

* Structured filtering
* Semantic similarity
* Embeddings
* Ranking
* Recency
* Confidence
* Memory type

The exact retrieval architecture will be designed later.

---

# 31. Chat Memory Retrieval

Chat Memory is automatically scoped to the current chat.

For example:

```text
Account
│
├── Chat A
│    └── Chat Memory A
│
├── Chat B
│    └── Chat Memory B
│
└── Chat C
     └── Chat Memory C
```

If the user is currently in Chat B:

```text
Supervisor
    ↓
Chat Memory B
```

Chat A's memory should not automatically enter Chat B.

---

# 32. Memory vs Analytical State

Memory and Analytical State are intentionally separate.

### Global Memory

Represents information worth remembering about the user across chats.

Example:

```text
User prefers bar charts.
```

### Chat Memory

Represents important information from the current conversation.

Example:

```text
The user is currently analyzing employee salary data.
```

### Analytical State

Represents the current analytical condition of the task.

Example:

```text
Current objective:
Compare average salary by department.

Relevant metric:
Salary.

Grouping:
Department.
```

---

# 33. Example of All Systems Together

Suppose the user says:

> "Remember that I prefer bar charts. Now compare average salary by department."

The system can represent the information as:

### Global Memory

```text
User prefers bar charts.
```

### Chat Memory

```text
The user is analyzing employee salary data.
```

### Analytical State

```text
Objective:
Compare average salary by department.

Metric:
Average salary.

Grouping:
Department.
```

### Metadata

```text
Dataset:
employees.xlsx

Sheet:
Employees

Column:
salary

Type:
numeric
```

### RAG

Only relevant if supporting documentary/contextual information is required.

This demonstrates why these systems must remain separate.

---

# 34. Memory and Analytical Knowledge

The architecture should therefore remain:

```text
ANALYTICAL KNOWLEDGE
│
├── Dataset Metadata
├── Analytical State
└── RAG Results
```

while Memory remains:

```text
MEMORY
│
├── Global Memory
└── Chat Memory
```

Recent Message Context exists as short-term context.

Memory should not be placed inside Analytical Knowledge.

Analytical Knowledge should not become a replacement for Memory.

---

# 35. Memory and RAG

Memory and RAG also serve different purposes.

### Memory

Answers:

> "What should the system remember about the user or this conversation?"

### RAG

Answers:

> "What relevant information can be retrieved from stored source material?"

For example:

```text
Global Memory:
User prefers concise answers.

RAG:
Company policy says annual leave is 18 days.

Analytical State:
Current analysis is comparing employee attrition.

Metadata:
attrition is a categorical column.
```

These should never be treated as the same type of information.

---

# 36. Memory Lifecycle

The complete lifecycle should support:

```text
CREATE
   ↓
STORE
   ↓
RETRIEVE
   ↓
UPDATE
   ↓
CONSOLIDATE
   ↓
DELETE
```

This applies primarily to Global Memory.

Chat Memory follows a similar lifecycle but is maintained according to the current conversation.

---

# 37. Memory Consolidation

Over time, repeated information can produce redundant memories.

For example:

```text
User likes bar charts.
User prefers bar charts.
User usually wants bar charts.
User asked for a bar chart.
User likes bar charts.
```

Keeping all of these independently is inefficient.

The Memory Manager can consolidate them into:

```text
User generally prefers bar charts when appropriate.
```

This keeps the memory store clean.

---

# 38. Memory Quality

The Memory Manager should aim to prevent:

```text
Duplicate memories
Contradictory memories
Temporary requests becoming permanent memories
Low-value memories
Outdated memories
Overly specific memories
Unnecessary conversation details
```

The goal is not to remember everything.

The goal is:

> **Remember the right things.**

---

# 39. User-Controlled Memory

Because Global Memory persists across chats, users should eventually have direct control over it.

A possible interface:

```text
Settings
   ↓
Memory
   ↓
Saved Memories
```

Users should be able to:

```text
View
Edit
Delete
Disable
```

their saved Global Memories.

This also provides transparency into what the system has remembered.

---

# 40. Memory Ownership

The final ownership model is:

| Operation                           | Owner                                   |
| ----------------------------------- | --------------------------------------- |
| Detect possible memory candidate    | Gateway / Agents / Background Processes |
| Evaluate Global Memory candidate    | **Memory Manager**                      |
| Write Global Memory                 | **Memory Manager**                      |
| Update Global Memory                | **Memory Manager**                      |
| Consolidate Global Memory           | **Memory Manager**                      |
| Delete Global Memory                | **Memory Manager / User Controls**      |
| Create Chat Memory                  | **Background Chat Memory Service**      |
| Update Chat Memory                  | **Background Chat Memory Service**      |
| Read Global Memory                  | Authorized components                   |
| Read Chat Memory                    | Current chat components                 |
| Maintain recent message context     | Application / Context Layer             |
| Direct Supervisor memory management | **No**                                  |

---

# 41. Complete System Interaction

The relationship between the major components can be represented as:

```text
                              USER
                                │
                                ▼
                        GATEWAY / APP LAYER
                                │
             ┌──────────────────┼──────────────────┐
             │                  │                  │
             ▼                  ▼                  ▼
      Analytical Request   Memory Candidate    Chat History
             │                  │                  │
             ▼                  ▼                  ▼
        SUPERVISOR         MEMORY MANAGER   BACKGROUND MEMORY
             │                  │                  │
             │                  ▼                  ▼
             │           GLOBAL MEMORY        CHAT MEMORY
             │
             │
             ├────── READ ───────► Global Memory
             │
             ├────── READ ───────► Chat Memory
             │
             ├────── READ ───────► Analytical State
             │
             ├────── QUERY ──────► Metadata
             │
             └────── QUERY ──────► RAG
```

---

# 42. Memory and Agent Architecture

The system should follow this general pattern:

```text
                    MEMORY SYSTEM
                         │
          ┌──────────────┴──────────────┐
          │                             │
          ▼                             ▼
   Global Memory                    Chat Memory
          │                             │
          ▼                             ▼
  Memory Manager              Background Service
       Agent
```

Other agents can communicate **memory candidates** to the Memory Manager when appropriate.

They do not directly manipulate persistent Global Memory.

---

# 43. Relationship With Analytical State JSON Whiteboard

There is a deliberate contrast between how state and memory are handled.

### Analytical State

```text
Supervisor
   ↓
update_analytical_state()
   ↓
JSON Whiteboard
   ↓
Strict Fixed Slots
```

### Global Memory

```text
User / Agent
   ↓
Memory Candidate
   ↓
Memory Manager
   ↓
Update / Reject
```

Both systems use a dedicated gatekeeper because both involve interpretation.

---

# 44. Why This Architecture Is Production-Oriented

This design provides:

### Separation of concerns

Each component has a clear responsibility.

### Reduced coupling

The Supervisor does not need to manage memory internals.

### Better memory quality

A dedicated Memory Manager can evaluate, consolidate, and resolve memory.

### Context efficiency

Only relevant memory is retrieved.

### Scalability

Memory processing can happen asynchronously.

### Maintainability

Memory implementation can evolve independently of analytical agents.

### User control

Global Memory can eventually be exposed through account settings.

### Better reliability

Individual agents cannot arbitrarily corrupt persistent memory.

---

# 45. Final Architecture

The finalized architecture is:

```text
                             USER
                               │
                               ▼
                        GATEWAY / APP
                               │
              ┌────────────────┴────────────────┐
              │                                 │
              ▼                                 ▼
       Analytical Request                  Memory Candidate
              │                                 │
              ▼                                 ▼
         SUPERVISOR                      MEMORY MANAGER
              │                                 │
              │                                 ▼
              │                          GLOBAL MEMORY
              │
              │
              ├────────────── READ ───────────────┐
              │                                   │
              ▼                                   ▼
       Analytical Knowledge                    MEMORY
              │                                   │
      ┌───────┼────────┐                 ┌────────┴────────┐
      │       │        │                 │                 │
      ▼       ▼        ▼                 ▼                 ▼
  Metadata State      RAG          Global Memory      Chat Memory
      │       │
      │       ▼
      │  State Agent
      │
      ▼
   Data / Analysis
              │
              ▼
       Structured Result
              │
              ▼
       SYNTHESIS AGENT
              │
              ▼
        FINAL RESPONSE
```

Chat Memory is maintained asynchronously:

```text
CHAT HISTORY
     │
     ▼
BACKGROUND MEMORY SERVICE
     │
     ▼
CHAT MEMORY
```

---

# 46. Final Responsibilities

## Memory Manager

The Memory Manager is responsible for:

```text
✓ Evaluating Global Memory candidates
✓ Extracting meaningful memories
✓ Classifying memories
✓ Creating Global Memory
✓ Updating Global Memory
✓ Deduplicating memories
✓ Resolving conflicts
✓ Consolidating memories
✓ Removing outdated memories
✓ Maintaining memory quality
```

---

## Background Chat Memory Service

The Chat Memory Service is responsible for:

```text
✓ Monitoring conversation history
✓ Identifying important conversation information
✓ Compressing long conversation history
✓ Updating Chat Memory
✓ Maintaining chat-specific context
```

---

## Supervisor

The Supervisor is responsible for:

```text
✓ Reading relevant memory
✓ Using memory during analytical planning
✓ Passing relevant context to agents
```

It is **not** responsible for:

```text
✗ Owning memory
✗ Directly writing Global Memory
✗ Maintaining Chat Memory
✗ Summarizing conversation history
✗ Managing memory lifecycle
```

---

# 47. Final Design Principle

The Memory System should follow this rule:

> **Memory is managed by dedicated memory components, not by the analytical orchestrator.**

More specifically:

> **Global Memory is managed by a dedicated Memory Manager that evaluates and maintains long-term user information, while Chat Memory is maintained by a background conversation-memory service that compresses and preserves important information from the current chat. The Supervisor primarily reads relevant memory and uses it as context for orchestration rather than managing memory itself.**

This keeps the architecture clean:

```text
Supervisor
    → Orchestrates

Memory Manager
    → Manages Global Memory

Chat Memory Service
    → Maintains Chat Memory

State Agent
    → Manages Analytical State

Metadata System
    → Manages Dataset Metadata

RAG System
    → Retrieves source information

Synthesis Agent
    → Produces the final user-facing response
```

This separation should remain a core architectural rule throughout the implementation of the Data Analyst Multi-Agent System.
