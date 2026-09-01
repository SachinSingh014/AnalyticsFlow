# Memory System — Finalized Requirements

## 1. Overview

The Data Analyst system will use a **three-layer memory/context architecture**.

The purpose is to provide continuity at three different levels:

1. **Global Memory** — remembers relevant information across the user's entire account.
2. **Chat Memory** — remembers important information specific to an individual chat.
3. **Recent Conversation Context** — keeps the most recent messages directly available for immediate conversational continuity.

The system should not rely on sending the entire conversation history to the LLM indefinitely.

Instead, older conversation information should be progressively represented through chat memory while the most recent conversation remains available as high-fidelity context.

---

# 2. Memory Architecture

```text
                         USER ACCOUNT
                              │
                              ▼
                       GLOBAL MEMORY
                              │
              Account-wide memories/preferences
                              │
             ┌────────────────┼────────────────┐
             │                │                │
             ▼                ▼                ▼
           CHAT A           CHAT B           CHAT C
             │                │                │
             ▼                ▼                ▼
        CHAT MEMORY A    CHAT MEMORY B    CHAT MEMORY C
             │
             ▼
     RECENT CONVERSATION
          CONTEXT
             │
             ▼
       CONTEXT ASSEMBLER
             │
             ▼
       SUPERVISOR / AGENTS
             │
             ▼
             LLM
```

---

# 3. Global Memory

## Purpose

Global Memory belongs to the **entire user account**.

It stores useful information that can potentially be relevant across multiple chats.

The concept is similar to the global memory functionality found in modern AI assistants.

```text
User Account
     │
     ▼
Global Memory
     │
     ├── Chat A
     ├── Chat B
     ├── Chat C
     └── Chat D
```

A global memory is not tied to one specific conversation.

---

## Examples

A user might tell the system:

> "I prefer revenue analysis to be shown monthly."

The system may store:

```text
Type:
Preference

Content:
User prefers monthly revenue analysis.

Scope:
Global
```

Another example:

```text
Type:
Preference

Content:
User prefers analytical answers with charts and supporting metrics.

Scope:
Global
```

---

# 4. Global Memory Retrieval

The system should **not automatically inject every global memory into every conversation**.

Instead, relevant memories should be retrieved based on the current request.

```text
Current User Request
        │
        ▼
Global Memory Retrieval
        │
        ├── Relevant Memory
        │       ↓
        │    Include
        │
        └── Irrelevant Memory
                ↓
              Ignore
```

This prevents the context from becoming unnecessarily large.

---

# 5. Chat-Based Memory

## Purpose

Every chat/session will have its own persistent memory.

When the user starts a new chat, that chat receives a separate memory scope.

```text
Account
│
├── Global Memory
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

Information from Chat A should not automatically become part of Chat B's chat memory.

---

# 6. Examples of Chat Memory

Suppose the user starts a chat called:

> "Analyze 2025 Sales"

Over the course of the conversation, the system may determine:

```text
Chat Memory

Objective:
Analyze 2025 sales performance.

Important context:
The analysis focuses on regional and product performance.

Previous findings:
Q3 revenue declined significantly.

User decisions:
Focus the investigation on regional performance.

Outstanding questions:
Determine the primary causes of the Q3 decline.
```

This allows the system to maintain continuity even when the conversation becomes very long.

---

# 7. Chat Memory vs Full Conversation History

Chat Memory should **not simply be a copy of the entire conversation**.

Instead, it should contain a compact representation of information that is important to preserve.

```text
Full Conversation
       │
       ▼
Memory Extraction
       │
       ▼
Important Information
       │
       ▼
Chat Memory
```

Examples of information worth retaining:

* Important objectives
* Important decisions
* Relevant context
* Important findings
* User instructions
* Conversation-level preferences
* Unresolved questions
* Important conclusions

Temporary or irrelevant conversation should not necessarily be stored.

---

# 8. Recent Conversation Context

The third layer is the **Recent Conversation Context**.

This is the layer originally intended to solve the problem where very long conversations eventually cause older information to fall outside the model's active context.

Instead of treating this as another long-term memory database, it should maintain the **most recent messages at high fidelity**.

Example:

```text
Recent Conversation Context

Message 96
Message 97
Message 98
Message 99
Message 100
Message 101
```

The exact number of messages is not finalized.

The initial concept is approximately **5–6 recent messages**, but the implementation should ultimately be based on context/token limits rather than a rigid message count.

---

# 9. Why Recent Context Is Necessary

Consider a long conversation:

```text
Message 1
Message 2
Message 3
...
Message 500
Message 501
Message 502
```

Sending every message to the LLM can become inefficient or eventually exceed the model's context window.

Instead:

```text
Older Conversation
       │
       ▼
   Chat Memory
       │
       │
Recent Messages
       │
       ▼
Recent Context
       │
       ▼
      LLM
```

This allows the system to preserve both:

* Long-term conversational understanding
* Immediate conversational continuity

---

# 10. Recent Context Should Preserve Exact Messages

Recent Conversation Context should preferably contain the **actual recent messages**, rather than another summary.

For example:

```text
User:
Compare Q3 revenue with Q2.

Assistant:
Q3 revenue was 18.4% lower than Q2.

User:
Now break that down by region.

Assistant:
...
```

This provides the LLM with exact wording and immediate context.

This is different from Chat Memory.

---

# 11. Chat Memory vs Recent Context

The distinction is:

| Feature      | Chat Memory                       | Recent Context                       |
| ------------ | --------------------------------- | ------------------------------------ |
| Scope        | Individual chat                   | Current conversation                 |
| Purpose      | Preserve important information    | Preserve immediate context           |
| Persistence  | Persistent                        | Temporary/active context             |
| Content      | Summarized/structured information | Actual recent messages               |
| Time horizon | Entire chat                       | Most recent messages                 |
| Used when    | Relevant information is needed    | Every current interaction            |
| Primary goal | Long-term continuity              | Short-term conversational continuity |

In simple terms:

> **Chat Memory = What is important from this conversation?**

> **Recent Context = What did we just talk about?**

---

# 12. Memory Extraction

The system should not necessarily store every message as a memory.

A memory extraction process should determine whether information is worth preserving.

```text
Conversation
     │
     ▼
Memory Extraction
     │
     ├── User preference?
     │
     ├── Important fact?
     │
     ├── Important decision?
     │
     ├── Important finding?
     │
     ├── Important instruction?
     │
     ├── Unresolved question?
     │
     └── Nothing important?
             │
             ▼
          Discard
```

Only useful information should become persistent memory.

---

# 13. Chat Memory Updating

Chat Memory should be updated as the conversation develops.

Conceptually:

```text
Conversation
     │
     ▼
Recent Context
     │
     │ Context grows
     ▼
Memory Extraction
     │
     ▼
Update Chat Memory
     │
     ▼
Older messages no longer
need to remain in active context
```

This allows the system to progressively compress older conversation information.

---

# 14. Context Assembly

When an agent needs to answer a user request, the system can construct its context from multiple sources.

```text
                    User Request
                         │
                         ▼
                  Context Assembly
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
 Global Memory      Chat Memory     Recent Context
        │                │                │
        └────────────────┼────────────────┘
                         │
                         ▼
                  Agent Context
                         │
                         ▼
                  Supervisor / Agent
                         │
                         ▼
                        LLM
```

Not every piece of global or chat memory needs to be included every time.

Relevant information should be selected.

Recent context should generally receive high priority because it represents the immediate conversation.

---

# 15. Memory Scope

The system must maintain clear boundaries between memory scopes.

```text
GLOBAL MEMORY
    │
    └── User Account
          │
          ├── Chat A
          │     └── Chat Memory A
          │
          ├── Chat B
          │     └── Chat Memory B
          │
          └── Chat C
                └── Chat Memory C
```

### Global Memory

Available across chats when relevant.

### Chat Memory

Available only within its associated chat.

### Recent Context

Associated with the currently active conversation.

---

# 16. Important Separation from Analytical State

Analytical State is **not part of this three-layer memory system**.

Analytical State will be treated as a separate subsystem.

For example:

```text
Context / Memory System
│
├── Global Memory
├── Chat Memory
└── Recent Conversation Context


Analytical System
│
├── Dataset State
├── Workspace State
├── Analysis State
├── Filters
├── Metrics
├── Queries
├── Findings
└── Generated Artifacts
```

Analytical State may later work together with RAG and other knowledge-retrieval mechanisms, but it is not considered one of the three memory layers defined here.

---

# 17. Final Memory Architecture

The finalized memory architecture is:

```text
                         USER ACCOUNT
                              │
                              ▼
                       ┌──────────────┐
                       │ Global Memory│
                       └──────┬───────┘
                              │
               ┌──────────────┼──────────────┐
               │              │              │
               ▼              ▼              ▼
            Chat A         Chat B         Chat C
               │              │              │
               ▼              ▼              ▼
         Chat Memory A   Chat Memory B   Chat Memory C
               │
               ▼
      Recent Conversation Context
               │
               ▼
        Context Assembly Layer
               │
               ▼
       Supervisor / Agent System
               │
               ▼
              LLM
```

---

# 18. Finalized Requirements

The following requirements are considered finalized:

### Global Memory

* The system will have account-level global memory.
* Global Memory belongs to the user's entire account.
* Global Memory can be relevant across multiple chats.
* Global Memory should not blindly be injected into every chat.
* Relevant global memories should be retrieved based on the current context.
* Global Memory can contain useful user preferences, facts, instructions, and other long-term information.

### Chat Memory

* Every chat will have its own persistent memory.
* Chat Memory is isolated to that individual chat.
* Starting a new chat creates a new chat-memory scope.
* Chat Memory preserves important information from the conversation.
* Chat Memory should represent important information rather than simply storing the entire conversation.
* Chat Memory can contain objectives, decisions, findings, context, instructions, and unresolved questions.

### Recent Conversation Context

* The system will maintain a recent-message context layer.
* Its initial concept is approximately the latest 5–6 messages.
* The final implementation should be context/token-budget aware rather than rigidly tied to a specific message count.
* Recent Context should preserve the actual recent messages.
* Recent Context provides high-fidelity short-term conversational continuity.
* Recent Context is not intended to be a long-term persistent memory store.

### Overall

The system will therefore have:

```text
1. Global Memory
   → Account-wide long-term memory

2. Chat Memory
   → Chat-specific long-term memory

3. Recent Conversation Context
   → Short-term high-fidelity conversation context
```

The three layers together prevent the system from depending on an ever-growing raw conversation history while still maintaining both **long-term continuity and immediate conversational awareness**.

---

# 19. Core Design Principle

> **Global Memory remembers what is relevant about the user across chats.**

> **Chat Memory remembers what is important about the current conversation.**

> **Recent Conversation Context preserves what was just discussed.**

These three layers form the finalized **Memory and Conversation Context System** for the Data Analyst platform.
