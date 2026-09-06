# Data & Workspace Architecture

## 1. Overview

The Data & Workspace Architecture defines how user accounts, chats, datasets, analytical sessions, analytical knowledge, memory, and generated artifacts are organized within the Data Analyst System.

For Version 1, the system will follow a **ChatGPT-like account and chat model** rather than introducing a separate Workspace entity.

The user's account acts as the top-level container, and each chat functions as an independent analytical environment.

---

# 2. Top-Level Architecture

The overall structure is:

User Account
│
├── Account Settings
├── AI Configuration
├── Global Memory
│
└── Chats
    │
    ├── Chat 1
    ├── Chat 2
    └── Chat 3

Each chat contains its own:

- Messages
- Chat-based memory
- Recent conversation memory
- Datasets
- Analytical State
- Analytical Knowledge
- RAG knowledge
- Generated artifacts

---

# 3. User Account

The user account is the highest-level container in Version 1.

A user signs into the system and can create multiple independent chats.

Conceptually:

User Account
│
├── Global Memory
├── AI Configuration
└── Chats

The account is responsible for account-level information and settings.

The account-level global memory is available across the user's chats, while chat-specific information remains isolated to its respective chat.

---

# 4. Chat Architecture

Every chat belongs to exactly one user account.

Example:

User Account
│
├── Chat A
├── Chat B
└── Chat C

Each chat represents an independent analytical session.

A chat contains:

Chat
│
├── Messages
├── Chat Memory
├── Recent Conversation Memory
├── Datasets
├── Analytical State
├── Analytical Knowledge
├── RAG Knowledge
└── Artifacts

The user can create a new chat whenever they want to start a separate analysis.

---

# 5. Chat-Owned Datasets

Datasets are **owned by individual chats**.

Example:

Chat A
│
├── sales.xlsx
├── employees.xlsx
└── report.pdf

Chat B
│
├── financial.xlsx
└── report.pdf

Datasets from Chat A are not automatically available in Chat B.

Datasets therefore do not persist between chats.

A new chat starts with its own dataset environment.

This keeps analytical contexts isolated and prevents unrelated datasets from being accidentally used in another analysis.

---

# 6. Multiple Datasets per Chat

A chat can contain multiple datasets.

Example:

Chat
│
├── sales.xlsx
├── employees.xlsx
├── performance.pdf
└── departments.xlsx

The system must support using multiple datasets in the same analysis.

For example:

Dataset A
+
Dataset B
+
Dataset C
↓
Combined Analysis

The system should support:

1. Automatic discovery of possible relationships between datasets.
2. User-defined relationships between datasets.

This allows the system to perform analysis that requires information from multiple sources.

---

# 7. Data Source Architecture

The internal architecture will use the generic concept of a **Data Source**.

This is important for future extensibility.

Instead of designing the system specifically around files, the architecture will treat different ways of obtaining data as different types of Data Sources.

Conceptually:

Data Source
│
├── File
│   ├── Excel
│   ├── Word
│   └── PDF
│
├── Database       ← Future Version
│
└── External       ← Future Version

## Version 1

Version 1 will primarily support:

- Excel
- Word
- PDF

Databases and additional external data sources can be introduced in later versions.

The architecture will therefore be extensible without requiring the entire data architecture to be redesigned later.

---

# 8. Data Source vs File-Centric Architecture

The distinction is architectural.

A file-centric architecture might look like:

ExcelManager
PDFManager
WordManager

This can become difficult to extend when new sources are introduced.

Instead, the system will conceptually use:

Data Source
│
├── File Source
├── Database Source
└── External Source

The File Source can then contain:

File Source
│
├── Excel
├── Word
└── PDF

This means Version 1 can remain focused on files while the underlying architecture remains ready for future database and external integrations.

---

# 9. MCP in Version 1

MCP will also be included in Version 1.

MCP will provide a standardized mechanism for connecting and calling external tools.

The core V1 data ingestion system will focus on:

- Excel
- Word
- PDF

while MCP provides an extensible mechanism for external tool capabilities.

MCP is therefore part of the system architecture even though the initial native data-source implementation is file-focused.

---

# 10. Dataset Lifecycle

The lifecycle of a dataset is conceptually:

File/Data Source
↓
Validation
↓
Processing
↓
Dataset Creation
↓
Metadata & Profiling
↓
Analytical Knowledge
↓
Active Dataset
↓
Available for Analysis

A dataset can subsequently become passive or be permanently deleted.

---

# 11. Active and Passive Dataset Buckets

Each chat maintains two operational dataset buckets:

Chat Dataset Storage
│
├── Active Dataset Bucket
│
└── Passive Dataset Bucket

## Active Dataset

An active dataset is currently available for normal analytical operations.

Example:

sales.xlsx
Status: ACTIVE

Agents may use active datasets when they are relevant to the user's request.

---

## Passive Dataset

A passive dataset still exists in the chat but should not be used automatically for analysis.

Example:

sales.xlsx
Status: PASSIVE

If the user says:

"Don't use sales.xlsx anymore."

the system should move the dataset from:

ACTIVE
↓
PASSIVE

The dataset is retained but excluded from normal analytical operations.

A passive dataset is therefore **not deleted**.

---

# 12. Reactivating a Dataset

A passive dataset can remain available to the user.

The user may explicitly choose to use/reactivate it later.

Conceptually:

PASSIVE
↓
User explicitly reactivates
↓
ACTIVE

This provides a distinction between temporarily excluding a dataset and permanently deleting it.

---

# 13. Permanent Dataset Deletion

Permanent deletion is a separate action.

If the user manually deletes a dataset:

Dataset
↓
User selects Delete
↓
Permanent Deletion

The dataset should no longer remain available in the chat.

Therefore:

Active
→ Passive = Exclusion from analysis

Delete
→ Permanent deletion = Dataset removal

These two operations must not be treated as the same action.

---

# 14. Duplicate Filename Handling

The system will not automatically decide how to handle a new version of a dataset.

If a user uploads a file whose name already exists in the same chat, the system will display a warning/pop-up.

Example:

A file named:

sales.xlsx

already exists.

The system displays a message such as:

"A file named sales.xlsx already exists in this chat."

The user then decides how to proceed.

Dataset version management is therefore controlled by the user rather than being automatically imposed by the system.

---

# 15. Dataset Metadata

Every dataset should have associated metadata.

Example:

Dataset
│
├── Dataset Name
├── File Type
├── File Size
├── Row Count
├── Columns
│   ├── Column Name
│   ├── Data Type
│   ├── Nullable
│   └── Description
├── Missing Values
├── Statistics
├── Structure
└── Relationships

The exact metadata schema will be finalized during the Data Ingestion and Processing Architecture phase.

---

# 16. Metadata and Analytical Knowledge

Dataset metadata will become part of the **Analytical Knowledge System**.

Conceptually:

Dataset
↓
Metadata Extraction
↓
Analytical Knowledge System

The Analytical Knowledge System can therefore maintain information about the datasets involved in the analysis.

For example:

Dataset:
employees.xlsx

Known information:

- Dataset structure
- Columns
- Data types
- Row count
- Statistical information
- Missing-value information
- Relationships with other datasets
- Relevant analytical context

This allows agents to access useful dataset knowledge without repeatedly processing the complete dataset.

---

# 17. Separation Between Dataset, Memory, and Analytical Knowledge

These three concepts must remain separate.

## Dataset

Represents the actual data being analyzed.

Example:

sales.xlsx

---

## Memory

Represents conversational and user context.

Examples:

- User preferences
- Previous conversation information
- Information that should be remembered across interactions

---

## Analytical Knowledge

Represents knowledge about the current analytical work.

Examples:

- Dataset metadata
- Analytical State
- Findings
- Relevant retrieved knowledge
- Established analytical context

Therefore:

Dataset
≠
Memory
≠
Analytical Knowledge

They interact with each other but have different responsibilities.

---

# 18. Analytical Session

Each chat functions as an analytical session.

The analytical session maintains the information required to continue analysis over time.

Conceptually:

Chat
│
└── Analytical Session
    │
    ├── Active Datasets
    ├── Passive Datasets
    ├── Analytical State
    ├── Analytical Knowledge
    ├── Findings
    ├── Queries
    └── Artifacts

The user can leave a chat and return later without having to restart the analytical work from the beginning.

---

# 19. Analytical State Persistence

The analytical state should persist within the chat.

For example:

User performs analysis
↓
Analytical State updated
↓
User leaves chat
↓
User returns later
↓
Existing Analytical State restored
↓
Analysis continues

This allows the system to maintain continuity during long analytical tasks.

---

# 20. Analytical State Reset

The user cannot casually reset the Analytical State.

If the user explicitly requests a reset, the system should first display a warning.

Example:

"Resetting the analytical state will remove the system's accumulated understanding of the current analysis and may affect its ability to continue the analysis consistently. Are you sure you want to proceed?"

Only after explicit confirmation should the system reset the Analytical State.

The system should not automatically reset Analytical State simply because a conversation becomes long.

---

# 21. Local Deployment

The system will support local operation.

Conceptually:

Local Application
│
├── User Account
├── Chats
├── Datasets
├── Memory
├── Analytical Knowledge
├── Analytical State
└── Artifacts

In local mode, the user's datasets will remain stored locally.

The system can use either:

- A locally running LLM
- An API-based LLM

according to the user's AI configuration.

---

# 22. Optional Cloud Saving from Local Mode

Local mode will provide the user with an option to save a local chat and its associated data to the cloud.

Conceptually:

Local Chat
│
├── Messages
├── Datasets
├── Memory
├── Analytical Knowledge
├── Analytical State
└── Artifacts
        │
        │ User chooses cloud save
        ↓
     Cloud Sync

Cloud saving is therefore optional in local mode rather than automatic.

This allows users to keep their work locally while still having the option to preserve selected chats in the cloud.

---

# 23. Hosted/Web Deployment

In the hosted version:

Browser
↓
Web Application
↓
User Account
↓
Chat
↓
Cloud Storage / Processing

The user's datasets, chats, analytical knowledge, memory, and artifacts are handled within the hosted cloud architecture.

The hosted system will use the same conceptual data model as the local system.

---

# 24. Artifacts

Generated analytical outputs belong to the chat.

Examples include:

- Charts
- Tables
- Reports
- Generated files
- Other analytical outputs

Conceptually:

Chat
│
└── Artifacts
    ├── Charts
    ├── Tables
    ├── Reports
    └── Generated Files

Artifacts remain associated with the chat so that users can access previous analytical outputs.

---

# 25. Overall Architecture

The resulting high-level architecture is:

USER ACCOUNT
│
├── Account Settings
├── AI Configuration
├── Global Memory
│
└── CHATS
    │
    ├── Chat A
    │   │
    │   ├── Messages
    │   ├── Chat Memory
    │   ├── Recent Conversation Memory
    │   │
    │   ├── Datasets
    │   │   ├── Active
    │   │   └── Passive
    │   │
    │   ├── Analytical Knowledge
    │   │   ├── Dataset Metadata
    │   │   ├── Analytical State
    │   │   └── RAG
    │   │
    │   └── Artifacts
    │
    ├── Chat B
    │   ├── Messages
    │   ├── Datasets
    │   ├── Analytical Knowledge
    │   └── Artifacts
    │
    └── Chat C
        ├── Messages
        ├── Datasets
        ├── Analytical Knowledge
        └── Artifacts

---

# 26. Core Architectural Principles

The Data & Workspace Architecture follows these principles:

1. **The user account is the top-level container in Version 1.**
2. **Every chat belongs to exactly one user account.**
3. **Datasets are chat-owned.**
4. **Datasets do not automatically persist between chats.**
5. **A chat can contain multiple datasets.**
6. **The architecture uses a generic Data Source abstraction.**
7. **Version 1 primarily supports Excel, Word, and PDF.**
8. **MCP is included in Version 1 for external tool integration.**
9. **Datasets can be active or passive.**
10. **Passive datasets are retained but excluded from normal analysis.**
11. **Manual deletion permanently removes a dataset.**
12. **Duplicate filenames trigger a user-facing warning.**
13. **Dataset metadata is part of the Analytical Knowledge System.**
14. **Analytical State persists within a chat.**
15. **Analytical State requires explicit confirmation before reset.**
16. **Artifacts belong to chats.**
17. **Local mode keeps data locally by default.**
18. **Local users can optionally save chats and datasets to the cloud.**
19. **Hosted mode stores data within the cloud architecture.**
20. **Dataset, Memory, and Analytical Knowledge remain separate architectural concepts.**

---

# 27. Deferred Design Decisions

The following implementation-level decisions will be finalized in later architecture stages:

- Exact database schema
- Dataset ID and entity structure
- File storage technology
- Local storage technology
- Cloud storage technology
- Exact metadata schema
- File parsing implementation
- PDF/Word extraction pipeline
- Excel processing pipeline
- Dataset profiling implementation
- Dataset relationship detection
- Caching strategy
- Cloud synchronization mechanism
- Detailed security and access-control model
- Exact MCP integration architecture