# Internal Data Representation Design

## 1. Purpose

This document defines the agreed conceptual design for the **internal representation of data** inside the production-grade Data Analyst Multi-Agent System.

The purpose is to establish how uploaded Excel workbooks, Word documents, and PDF documents become standardized internal objects that can be understood and used by analytical agents.

The design must preserve a clear distinction between:

- Original user-provided data
- Logical Dataset representation
- Individual Data Objects
- Metadata
- Data Profiles
- Relationships
- Analytical Knowledge
- Analytical State
- RAG / Knowledge Retrieval
- Memory

A major architectural goal is to avoid unnecessarily creating additional top-level systems. Dataset and Data Object concepts belong to the Data & Workspace Architecture, while Analytical Knowledge, Analytical State, RAG, and Memory remain distinct responsibilities.

---

## 2. Core Architectural Principle

> **Dataset ≠ raw file ≠ RAG content ≠ Analytical Knowledge ≠ Analytical State.**

These components are related, but have different responsibilities.

The system should not turn every uploaded file into one large object containing everything.

Instead, it should maintain logical relationships between different representations:

```text
Data Source
     ↓
Dataset
     ↓
Data Objects
     ↓
Actual Data Storage

Dataset Understanding
     ↓
Metadata + Profile + Relationships
     ↓
Analytical Knowledge

Current Analysis
     ↓
Analytical State

Textual Knowledge
     ↓
RAG / Retrieval
```

---

## 3. High-Level Data Architecture

```text
                         ACCOUNT / WORKSPACE
                                  │
                ┌─────────────────┼─────────────────┐
                │                 │                 │
              CHATS             MEMORY            Other
                │
                ▼
               CHAT
                │
       ┌────────┴────────┐
       │                 │
    Messages          DATASETS
                         │
              ┌──────────┼──────────┐
              │          │          │
            Excel       Word       PDF
              │          │          │
              └──────────┼──────────┘
                         │
                         ▼
                  DATASET OBJECT
                         │
             ┌───────────┼───────────┐
             │           │           │
           Source    Data Objects  References
             │           │           │
             ▼           ▼           ▼
        File/Data     Data/Data   Knowledge/
         Storage       Storage       RAG
             │           │           │
             └───────────┼───────────┘
                         │
                         ▼
               ANALYTICAL KNOWLEDGE
                         │
                ┌────────┴────────┐
                │                 │
             Metadata       Analytical State
                │                 │
                └────────┬────────┘
                         ▼
                      AGENTS
```

This is a logical architecture. The objects do not need to be physically stored together.

---

## 4. No Additional Top-Level Data Intelligence System

A separate top-level "Data System" does not need to be introduced.

The existing architecture already provides the required responsibilities:

```text
Memory System
Analytical Knowledge System
Data/Workspace Storage
RAG / Retrieval
```

Data Storage is infrastructure rather than another intelligent reasoning system.

The Dataset abstraction belongs to the Data & Workspace Architecture. It provides a logical representation of uploaded data and references the appropriate storage locations.

---

## 5. Data Source

A **Data Source** represents the original source from which a Dataset originated.

Version 1 primarily supports:

```text
Data Source
│
├── Excel
├── Word
└── PDF
```

Future versions may support:

```text
Database
External Services
MCP-connected Sources
Other External Data Sources
```

The Dataset abstraction should not depend on the source being an Excel, Word, or PDF file.

---

## 6. Dataset

The **Dataset** is the system's canonical logical representation of one uploaded source.

For example:

```text
employees.xlsx
        ↓
     Dataset
```

The Dataset is not the actual Excel file.

It is a logical object that identifies the source and connects all representations associated with it.

```text
Dataset
│
├── Dataset Identity
├── Source Information
├── Dataset Structure
├── Data Objects
├── Metadata
├── Profile
├── Relationships
└── Knowledge References
```

The Dataset acts as the parent/reference for information generated from the source.

---

## 7. Where the Dataset Object Is Stored

The Dataset object itself should be stored in the application's database.

Conceptually:

```text
Application Database

datasets
────────────────────────────
id
chat_id
name
source_type
status
storage_reference
created_at
...
```

The database stores the logical Dataset record.

It should not contain the complete original Excel, Word, or PDF content.

Instead, the Dataset contains references to where the actual content is stored.

```text
Dataset
│
├── id = dataset_123
├── name = employees.xlsx
├── source_type = excel
├── chat_id = chat_456
├── status = active
└── storage_reference
          ↓
      Actual File
```

---

## 8. Physical Storage vs Logical Representation

The logical Dataset and its physical data do not have to exist in the same storage system.

```text
                    DATASET
                       │
          ┌────────────┼────────────┐
          │            │            │
          ▼            ▼            ▼
      Database     File Storage  Data Storage
       Record       Original      Structured
                    Source          Data
```

The Dataset provides relationships between these representations.

This supports both local and hosted deployments using different physical storage technologies.

---

## 9. Original File Storage

The original user-provided file should be preserved in file/object storage.

Hosted mode may use cloud object storage.

Local mode may use local filesystem/object storage.

Conceptually:

```text
File Storage
│
└── User / Chat / Dataset
        │
        └── employees.xlsx
```

Local example:

```text
datasets/
└── chat_456/
    └── dataset_123/
        └── employees.xlsx
```

The exact storage technology is a later implementation decision.

---

## 10. Original Data Must Remain Unmodified

The system must not modify original user-provided data.

If analytical cleaning or transformation is required, it should operate on a separate working/derived representation.

```text
Original Dataset
      │
      ├── READ ONLY
      │
      └── Derived / Working Representation
              │
              ├── Cleaning
              ├── Normalization
              └── Transformation
```

The original source remains preserved.

---

## 11. Data Objects

Inside a Dataset, the system uses the concept of a **Data Object**.

A Data Object represents an individual logical piece of the source.

For Excel:

```text
Dataset: employees.xlsx
│
└── Data Objects
    ├── Employees
    ├── Departments
    └── Attendance
```

For PDF:

```text
Dataset: report.pdf
│
└── Data Objects
    ├── Text Section
    ├── Table 1
    └── Table 2
```

For Word:

```text
Dataset: policy.docx
│
└── Data Objects
    ├── Section 1
    ├── Table 1
    └── Section 2
```

Data Objects provide a common abstraction that allows agents to work with individual logical pieces of a Dataset.

---

## 12. Data Object Types

Data Objects can broadly represent structured or unstructured content.

### Structured

```text
Structured Data Object
│
├── Table
├── Dataset
└── Records
```

### Unstructured

```text
Unstructured Data Object
│
├── Text
├── Section
└── Document Content
```

This distinction is useful for agent routing.

```text
"Calculate average salary"
        ↓
Structured Data Object
        ↓
Data Analysis Agent
```

Whereas:

```text
"What does the leave policy say?"
        ↓
Unstructured Knowledge
        ↓
RAG / Knowledge Retrieval
```

---

## 13. Excel Internal Representation

An Excel workbook is treated as one Dataset containing multiple Data Objects.

Example:

```text
company_data.xlsx
│
├── Employees
├── Departments
└── Attendance
```

Internally:

```text
Dataset
│
├── Source
│   └── company_data.xlsx
│
├── Data Objects
│   ├── Employees
│   ├── Departments
│   └── Attendance
│
├── Metadata
├── Profile
├── Relationships
└── Knowledge References
```

The workbook identity is retained while individual sheets remain separately addressable.

This preserves the contextual relationship between sheets that belong to the same workbook.

---

## 14. Why Excel Sheets Are Separate Data Objects

Different sheets may contain related information.

Example:

```text
Employees
employee_id | name | department_id

Departments
department_id | department_name

Attendance
employee_id | date | status
```

The system should know that all three objects originated from:

```text
company_data.xlsx
```

This allows analytical agents to reason across the workbook.

---

## 15. PDF Internal Representation

A PDF containing both text and tables should not be represented as one giant text object.

Example:

```text
report.pdf

Page 1
  Executive Summary

Page 2
  Employee Statistics
  [TABLE]

Page 3
  Performance Analysis
  [TABLE]
```

Logical representation:

```text
Dataset: report.pdf
│
├── Document Structure
│
├── Text Section
│   └── Executive Summary
│
├── Table Object
│   └── Employee Statistics
│
├── Text Section
│   └── Performance Analysis
│
└── Table Object
    └── Performance Data
```

Text can contribute to knowledge/RAG, while tables can become structured Data Objects.

---

## 16. Word Internal Representation

A Word document can contain both textual and structured information.

Example:

```text
HR_Policy.docx

Heading
Employee Leave Policy

Paragraph
Employees are entitled to...

Table
Leave Categories | Days
Casual          | 12
Sick            | 10
```

Internal representation:

```text
Dataset
│
├── Document Structure
│
├── Section
│   └── Employee Leave Policy
│
├── Text Object
│   └── Employees are entitled to...
│
└── Table Object
    ├── Leave Categories
    └── Days
```

Tables become structured representations where possible, while text remains available as knowledge content.

---

## 17. Structured Information Extraction

The system should not assume that Word and PDF files are entirely unstructured.

Whenever structured information can be extracted, it should be represented structurally.

```text
PDF
│
├── Text
│    ↓
│   Knowledge / RAG
│
└── Table
     ↓
   Structured Dataset
```

And:

```text
Word
│
├── Text
│    ↓
│   Knowledge / RAG
│
└── Table
     ↓
   Structured Dataset
```

This allows analytical agents to perform calculations on extracted tables rather than relying on an LLM to reason over raw text.

---

## 18. Data Object Storage

Data Objects are logical representations.

Their actual contents should be stored in appropriate data storage rather than being copied into Analytical State.

```text
Dataset
│
└── Data Objects
    │
    ├── Employees
    ├── Departments
    └── Attendance
            │
            ▼
       Data Storage
```

A Data Object record can contain a reference to the actual stored data.

Conceptually:

```text
Data Object
│
├── object_id
├── dataset_id
├── object_type
├── name
├── schema_reference
└── storage_reference
```

The exact fields remain an implementation decision.

---

## 19. Application Database

The application database stores system-level logical objects and relationships.

```text
Application Database
│
├── Users
├── Chats
├── Messages
├── Datasets
├── Data Objects
├── Dataset Metadata
├── Relationships
└── Storage References
```

The database does not need to contain every byte of every uploaded dataset.

It primarily maintains structured representations and references.

---

## 20. Data Storage

Data Storage contains the actual data required for analytical operations.

```text
Data Storage
│
├── Original Files
├── Structured Data
├── Extracted Tables
└── Other Dataset Representations
```

The exact physical storage/query technology is a later architectural decision.

---

## 21. Metadata

Metadata describes relatively stable facts about the Dataset and its Data Objects.

Think:

> **"What is this?"**

Examples:

```text
Metadata
│
├── Dataset ID
├── File Name
├── File Type
├── Source Type
├── Sheet Names
├── Object Names
├── Column Names
├── Data Types
├── Row Count
├── Column Count
└── Storage Reference
```

Metadata is primarily descriptive.

---

## 22. Data Profile

The Data Profile describes what the actual data looks like.

Think:

> **"What does the data look like?"**

Example:

```text
Dataset: Employees

Profile
├── Rows: 12,540
├── Columns: 14
├── Missing Values
├── Unique Values
├── Numeric Statistics
├── Date Range
├── Categorical Distribution
└── Potential Anomalies
```

Metadata might say:

```text
salary → numeric
```

while the profile might contain:

```text
salary
├── min
├── max
├── mean
├── median
└── missing_count
```

---

## 23. Relationships

Relationships between Data Objects should be represented explicitly.

Example:

```text
Employees.department_id
        │
        ▼
Departments.department_id
```

or:

```text
Employees.employee_id
        │
        ▼
Attendance.employee_id
```

A relationship can conceptually contain:

```text
Relationship
├── source_object
├── source_column
├── target_object
├── target_column
├── relationship_type
└── confidence
```

---

## 24. Detected vs Confirmed Relationships

The system should distinguish between relationships that are inferred and relationships that are confirmed.

For example:

```text
Employees.department_id
        ↓
Departments.department_id
```

may be an automatically detected relationship.

It should not necessarily be treated as an absolute fact.

Conceptually:

```text
Relationship
├── Detection Method
│   ├── inferred
│   └── confirmed
│
└── Confidence
```

This prevents uncertain schema relationships from being presented as facts.

---

## 25. Analytical Knowledge System

The Analytical Knowledge System stores information that helps agents understand and reason about available datasets.

It should not simply store the entire dataset again.

Example:

```text
Dataset: employees.xlsx

Analytical Knowledge
│
├── Contains Employees sheet
├── Contains Departments sheet
├── Employees has 12,540 rows
├── Employees has 14 columns
├── salary is numeric
├── joining_date is a date
├── department is categorical
├── Employees.department_id
│      may relate to Departments.department_id
└── Other analytical observations
```

Its purpose is to provide analytical context without requiring the LLM to ingest complete raw datasets.

---

## 26. Metadata vs Analytical Knowledge

### Metadata

Describes stable facts:

```text
"Employees has 14 columns."
"salary is numeric."
```

### Analytical Knowledge

Contains information useful for reasoning:

```text
"The Employees dataset contains salary information
that can be aggregated by department."
```

Metadata describes the source.

Analytical Knowledge helps agents understand how the source can be used analytically.

---

## 27. Analytical State

Analytical State represents the **current analytical situation**.

Think:

> **"What are we currently doing with this data?"**

Examples:

```text
Analytical State
│
├── Current analytical focus
├── Relevant datasets
├── Relevant columns
├── Current analytical goal
├── Previously established analytical findings
├── Current filters
├── Current assumptions
├── Relationships currently being investigated
└── Current analysis context
```

Unlike metadata, Analytical State is dynamic and changes as the conversation progresses.

---

## 28. Metadata vs Analytical State

### Metadata

```text
Employees
├── 12,540 rows
├── 14 columns
├── salary = numeric
└── department = categorical
```

These are characteristics of the dataset.

### Analytical State

```text
Current question:
Compare salary between departments.

Relevant dataset:
Employees

Relevant field:
salary

Current grouping:
department
```

This is the current analytical context.

---

## 29. RAG

RAG should not be treated as the Dataset itself.

RAG is a **retrieval mechanism** over appropriate knowledge/content.

```text
Document Content
       ↓
Knowledge Representation
       ↓
RAG Index
       ↓
Retrieval
       ↓
Relevant Knowledge
       ↓
Agent / LLM
```

Example:

```text
HR_policy.pdf
      ↓
Extracted Text
      ↓
Knowledge Representation
      ↓
Chunks / Index
      ↓
RAG
```

The original PDF remains in storage.

RAG provides a way to retrieve relevant portions.

---

## 30. RAG vs Analytical Knowledge

### Analytical Knowledge

Represents what the system knows about the analytical environment.

```text
Employees contains salary data.
Departments contains department information.
```

### RAG

Provides a retrieval mechanism for relevant content.

```text
User asks:
"What does the leave policy say about sick leave?"

RAG retrieves:
Relevant section from HR_policy.pdf
```

Therefore:

```text
Analytical Knowledge
      ≠
RAG
```

RAG can operate over appropriate knowledge/content associated with datasets.

---

## 31. RAG vs Analytical State

Similarly:

```text
RAG
→ Retrieval mechanism

Analytical State
→ Current analytical context
```

Example:

```text
User:
"Now compare that with the leave policy."

Analytical State
→ Current topic = employee analysis

RAG
→ Retrieves relevant leave-policy section
```

They work together but are not the same.

---

## 32. Dataset Knowledge References

The Dataset can contain references to knowledge representations.

```text
Dataset
│
├── Source
├── Data Objects
├── Metadata
├── Profile
├── Relationships
└── Knowledge References
        │
        ├── Knowledge representation
        └── RAG references
```

The Dataset does not have to contain the actual RAG index.

It can reference it.

---

## 33. Full Dataset Logical Model

```text
Dataset
│
├── Identity
│   ├── dataset_id
│   ├── name
│   └── status
│
├── Source
│   ├── source_type
│   ├── original_filename
│   └── storage_reference
│
├── Data Objects
│   ├── Object A
│   ├── Object B
│   └── Object C
│
├── Metadata
│
├── Profile
│
├── Relationships
│
└── Knowledge References
```

This is the logical model.

The physical components can be distributed across:

```text
Application Database
Data/File Storage
Analytical Knowledge Storage
RAG/Knowledge Storage
```

---

## 34. Complete Storage Architecture

```text
                           USER
                            │
                            ▼
                          CHAT
                            │
                            ▼
                         DATASET
                            │
              ┌─────────────┼─────────────┐
              │             │             │
              ▼             ▼             ▼
           SOURCE      DATA OBJECTS   REFERENCES
              │             │             │
              ▼             ▼             ▼
         FILE STORAGE   DATA STORAGE   KNOWLEDGE/RAG
              │             │             │
              └─────────────┼─────────────┘
                            │
                            ▼
                    DATASET UNDERSTANDING
                            │
                 ┌──────────┼──────────┐
                 │          │          │
              Metadata   Profile   Relationships
                 │          │          │
                 └──────────┼──────────┘
                            ▼
                  ANALYTICAL KNOWLEDGE
                            │
                            ▼
                    ANALYTICAL STATE
                            │
                            ▼
                         AGENTS
                            │
                            ▼
                           LLM
```

---

## 35. Three Main Physical Storage Responsibilities

### A. Application Database

Stores system objects and relationships.

```text
Database
│
├── Users
├── Chats
├── Messages
├── Datasets
├── Data Objects
├── Metadata
├── Relationships
└── References
```

### B. File/Data Storage

Stores actual user data.

```text
Storage
│
├── Original Excel
├── Original Word
├── Original PDF
├── Extracted structured data
└── Other dataset representations
```

### C. Analytical Knowledge Storage

Stores analytical understanding.

```text
Analytical Knowledge
│
├── Metadata
├── Profiles
├── Relationships
├── Knowledge
├── RAG references/indexes
└── Analytical State
```

These are storage responsibilities, not necessarily separate user-facing systems.

---

## 36. Agent Access Model

Agents should not need to understand whether the original source was Excel, Word, or PDF.

They should interact with standardized Dataset/Data Object interfaces.

Conceptually:

```text
Analysis Agent
       │
       ▼
Dataset Interface
       │
       ├── get_metadata()
       ├── get_schema()
       ├── get_profile()
       ├── get_objects()
       ├── query_data()
       └── retrieve_knowledge()
```

The agent works with the canonical representation rather than directly interacting with format-specific parsers.

---

## 37. Agent Data Retrieval Example

Suppose the user asks:

> "Which department has the highest average salary?"

The intended flow is:

```text
User Question
      ↓
Supervisor
      ↓
Analytical Knowledge
      │
      ├── Dataset = employees.xlsx
      ├── Relevant object = Employees
      └── Relevant column = salary
      ↓
Analysis Agent
      ↓
Query Data Storage
      ↓
Calculate Average Salary
      ↓
Result
      ↓
LLM Interpretation
      ↓
Final Answer
```

The complete Excel workbook does not need to be inserted into LLM context.

---

## 38. LLM Context Strategy

The LLM should primarily receive relevant information rather than every byte of every dataset.

Conceptually:

```text
User Request
     +
Memory
     +
Relevant Analytical Knowledge
     +
Relevant Retrieved Knowledge
     +
Relevant Analytical Results
```

The actual dataset remains available to the analytical execution layer.

This reduces unnecessary context consumption.

---

## 39. Context Management

Because users may upload many datasets, the system must dynamically control what information is exposed to the Supervisor Agent and other LLM calls.

Avoid:

```text
All Files
   ↓
All Raw Data
   ↓
LLM Context
```

Prefer:

```text
Many Datasets
      ↓
Metadata / Knowledge
      ↓
Relevant Dataset Identification
      ↓
Relevant Data Retrieval
      ↓
Analysis
      ↓
Relevant Result
      ↓
LLM
```

This is important for preventing context exhaustion.

The exact context-management implementation remains a later technical decision.

---

## 40. Example: Complete Excel Flow

```text
employees.xlsx
      │
      ▼
Original File Storage
      │
      ▼
Dataset
      │
      ├── Employees Data Object
      ├── Departments Data Object
      └── Attendance Data Object
              │
              ▼
        Structured Data Storage
              │
              ▼
      Metadata + Profile
              │
              ▼
     Analytical Knowledge
              │
              ▼
      Relationship Detection
              │
              ▼
       Analytical State
              │
              ▼
            Agent
              │
              ▼
       Query Data Storage
              │
              ▼
           Result
```

---

## 41. Example: Complete PDF Flow

```text
report.pdf
      │
      ▼
Original File Storage
      │
      ▼
Dataset
      │
      ├── Text Sections
      │       ↓
      │    Knowledge
      │       ↓
      │      RAG
      │
      ├── Table 1
      │       ↓
      │    Structured Data
      │
      └── Table 2
              ↓
           Structured Data
```

The PDF can therefore become both:

```text
Knowledge
+
Structured Data
```

when the content supports both representations.

---

## 42. Example: Complete Word Flow

```text
policy.docx
      │
      ▼
Original File Storage
      │
      ▼
Dataset
      │
      ├── Sections
      │      ↓
      │   Knowledge / RAG
      │
      └── Tables
             ↓
         Structured Data
```

---

## 43. Final Conceptual Hierarchy

```text
ACCOUNT / WORKSPACE
│
└── CHAT
    │
    ├── Messages
    │
    └── DATASETS
        │
        ├── Dataset A
        │   │
        │   ├── Source
        │   │
        │   ├── Data Objects
        │   │   ├── Object 1
        │   │   ├── Object 2
        │   │   └── Object 3
        │   │
        │   ├── Metadata
        │   ├── Profile
        │   ├── Relationships
        │   └── Knowledge References
        │
        └── Dataset B
```

Physical storage relationship:

```text
Dataset
│
├── Source
│     └── File Storage
│
├── Data Objects
│     └── Data Storage
│
├── Metadata
│     └── Application Database / Analytical Knowledge
│
├── Profile
│     └── Analytical Knowledge
│
├── Relationships
│     └── Analytical Knowledge
│
└── Knowledge References
      └── Knowledge / RAG Storage
```

---

## 44. Responsibility Boundaries

| Component | Primary Responsibility |
|---|---|
| **Data Source** | Identifies where the data originated |
| **Dataset** | Canonical logical representation of one source |
| **Data Object** | Represents an individual logical piece of a Dataset |
| **Application Database** | Stores logical system objects and relationships |
| **File/Data Storage** | Stores actual user data and source files |
| **Metadata** | Describes stable characteristics of datasets/objects |
| **Profile** | Describes statistical/structural characteristics of data |
| **Relationships** | Represents relationships between data objects |
| **Analytical Knowledge** | Stores knowledge useful for analytical reasoning |
| **Analytical State** | Stores current analytical context |
| **RAG** | Retrieves relevant textual/knowledge content |
| **Memory** | Stores account-level and chat-level conversational information |
| **Agents** | Use standardized representations to perform analytical work |

---

## 45. Core Principles

1. Dataset is the canonical logical representation of an uploaded source.
2. A Dataset is not the original file itself.
3. The original file remains preserved in file/object storage.
4. Actual dataset contents remain in appropriate data storage.
5. Data Objects represent logical pieces of a Dataset.
6. Excel workbooks remain identifiable as one Dataset while sheets become separate Data Objects.
7. PDF and Word documents can produce both structured and unstructured Data Objects.
8. Structured information should be extracted whenever possible.
9. Original user data must never be modified.
10. Cleaning/transformation should use derived or working representations.
11. Metadata describes what the data is.
12. Profiles describe what the data looks like.
13. Relationships describe how Data Objects may connect.
14. Analytical Knowledge stores information useful for analytical reasoning.
15. Analytical State represents the current analytical context.
16. RAG is a retrieval mechanism, not the Dataset itself.
17. RAG remains distinct from Analytical State.
18. The complete dataset should not be blindly inserted into LLM context.
19. Agents should interact through standardized Dataset/Data Object interfaces.
20. No unnecessary additional top-level Data Intelligence System should be introduced.
21. Local and hosted deployments can use different physical storage implementations while maintaining the same logical architecture.
22. The architecture should remain extensible to future database and external sources.

---

## 46. Remaining Technical Decisions

The conceptual architecture is established, but these implementation decisions remain for later:

- Exact database schema
- Exact Dataset fields
- Exact Data Object fields
- Dataset versioning implementation
- Structured-data storage/query engine
- Excel processing library
- Word processing library
- PDF processing library
- Exact metadata schema
- Exact profiling schema
- Relationship-detection implementation
- Derived/working dataset architecture
- RAG storage/index
- Embedding strategy
- Chunking strategy
- Knowledge representation format
- Analytical State schema
- Context-management strategy
- Local storage implementation
- Cloud storage implementation
- Data lifecycle implementation
- Performance and scaling strategy
- Security and isolation implementation

These should be finalized after the conceptual model, not before it.
