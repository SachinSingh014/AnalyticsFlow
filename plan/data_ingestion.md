# Data Ingestion & Processing Architecture

## 1. Overview

The Data Ingestion & Processing Architecture defines how files uploaded by users are received, validated, processed, analyzed, converted into standardized datasets and knowledge representations, and made available to the multi-agent analytical system.

Version 1 will primarily support:

- Excel
- Word
- PDF

The architecture will be designed around a generic **Data Source → Dataset** abstraction so that additional data sources such as databases and external systems can be introduced in future versions without redesigning the entire ingestion architecture.

The user experience will intentionally resemble familiar AI applications such as ChatGPT and Gemini, while the underlying ingestion and analytical processing pipeline will be custom-built.

---

## 1.5 The Dataset Registry vs Data Objects & Metadata

It is critical to distinguish between the **Dataset Registry** and the actual **Data Objects / Metadata**:

1. **The Dataset Registry (Alias Mapping):**
   - The registry is simply a mapping list of the datasets uploaded by the user. 
   - It acts as an address book. When a user refers to "the Q3 sales data" in natural language, the registry resolves this fuzzy alias to the exact system filename (e.g., `q3_sales_data_final.xlsx`).
   - The registry does *not* contain the actual data or column schemas.

2. **Metadata and Data Objects:**
   - These are separate physical and conceptual assets created by the **Data Ingestion Pipeline**.
   - When a user uploads a file, the ingestion pipeline reads it, converts it into a standardized **Data Object** (e.g., a cleaned CSV/Parquet file, or a Vector DB chunk), and extracts the **Metadata** (e.g., column names, data types, statistical profiles).
   - *For the exact JSON schema formats extracted by this pipeline, see [Metadata Schema Architecture](metadata_schema.md).*
   - This metadata is stored in a separate metadata database (like SQLite/JSON) for the Data Strategist to read, while the Data Objects are stored in the filesystem/database for the Code Executor or Semantic Retriever to query.


---

## 2. User File Upload Experience

The file-upload experience will follow a ChatGPT/Gemini-style chat interface.

The user will have a `+` button near the chat input.

Example:

```text
Chat Input
┌──────────────────────────────────────────────┐
│ +  Type your message...                 Send │
└──────────────────────────────────────────────┘
```

When the user clicks +:

```
+ Button
   ↓
Operating System File Explorer
   ↓
User selects one or multiple files
   ↓
Files become attached to the chat message
```

The user can attach files at any point during an ongoing conversation.

File uploads are therefore not restricted to the beginning of a chat.

## 3. Multiple File Upload

Users can upload multiple files simultaneously.

Example:

```
User
│
├── employees.xlsx
├── performance.xlsx
├── report.pdf
└── policy.docx
```

All selected files are attached to the current message.

There is currently:

- No fixed maximum number of files per chat.
- No fixed maximum file size.

These limits may be introduced later based on actual system requirements and user needs.

## 4. Dynamic File and Context Management

Although there is no fixed file-count limit in Version 1, the system must not blindly place all uploaded datasets or their complete contents into the LLM context.

The number and amount of information exposed to the Supervisor Agent must be dynamically managed according to the available context capacity.

Conceptually:

```
Many Files
     ↓
Dataset Representations
     ↓
Metadata
     ↓
Analytical Knowledge
     ↓
Context Management
     ↓
Relevant Information
     ↓
Supervisor Agent
```

The system should therefore be capable of supporting an arbitrary number of datasets without causing the Supervisor Agent to unnecessarily run out of context.

The actual context-management strategy will be finalized during the agent and orchestration architecture phase.

## 5. Drag-and-Drop

Drag-and-drop file uploading will not be included in the initial Version 1 implementation.

However, if Version 1 development is completed earlier than expected, drag-and-drop may be added to Version 1.

Otherwise, it can be introduced in a later version.

The primary Version 1 upload mechanism is:

```
+ Button
   ↓
File Explorer
   ↓
File Selection
```

## 6. File + User Instruction Workflow

The user can attach a file with or without an analytical instruction.

**Case A: File with an instruction**

Example:

`[employees.xlsx]`

"Find the department with the highest average salary."

After the user presses Enter:

```
File
+
User Instruction
        ↓
File Processing
        ↓
Dataset Understanding
        ↓
Metadata + Analytical State
        ↓
Supervisor
        ↓
Requested Analysis
```

**Case B: File without an instruction**

Example:

`[employees.xlsx]`

The user presses Enter.

The system first analyzes the uploaded file.

After the file has been understood:

```
File Processing
      ↓
Metadata
      ↓
Analytical State
      ↓
Supervisor
      ↓
Global Memory
      ↓
Possible Analysis Recommendations
```

The Supervisor Agent can use the user's Global Memory to understand relevant preferences or context before recommending useful analyses.

## 7. File Processing Trigger

A file is processed when the user submits the message containing the attachment.

The system does not wait until a later analytical request to understand the file.

The workflow is:

```
User attaches file
       ↓
User optionally writes instruction
       ↓
User presses Enter
       ↓
File processing begins
```

This processing occurs every time a new file is attached and submitted.

## 8. Visible Processing Status

The user should be able to see that file analysis is taking place.

Example:

`employees.xlsx`

⟳ Analyzing file...
✓ File uploaded
✓ File validated
✓ Reading workbook
✓ Analyzing sheets
✓ Detecting headers
✓ Detecting data types
✓ Generating metadata
✓ Updating analytical knowledge
✓ Ready

For multiple files:

Analyzing 3 files...
✓ employees.xlsx
⟳ performance.xlsx
⟳ report.pdf

The interface should clearly communicate processing progress instead of making the user think the system is unresponsive.

## 9. Supported V1 File Types

Version 1 will support three primary file types:

```
Files
│
├── Excel
├── Word
└── PDF
```

Future versions can introduce additional sources.

The underlying architecture will not be restricted to these three formats.

## 10. Generic Data Source Architecture

The system will use a generic Data Source abstraction.

Conceptually:

```
Data Source
│
├── File
│   ├── Excel
│   ├── Word
│   └── PDF
│
├── Database          ← Future
│
└── External Source   ← Future
```

Version 1 implements the File branch.

The architecture is therefore extensible while the implementation remains focused on the initial requirements.

## 11. Excel Processing

Excel workbooks will be represented hierarchically.

Example:

```
Chat
│
└── Datasets
    │
    └── Files
        │
        └── Excel
            │
            └── employees.xlsx
                │
                ├── Employees
                ├── Departments
                └── Performance
```

The workbook remains identifiable as a single uploaded file.

However, each sheet becomes separately addressable within the system.

This allows the system to preserve the relationship and context between sheets originating from the same workbook.

## 12. Excel Sheet Processing

Every sheet in an uploaded Excel workbook will be automatically inspected.

The system will:

- Read the workbook.
- Inspect all sheets.
- Analyze the structure of each sheet.
- Detect headers.
- Detect data types.
- Identify usable tabular data.
- Create appropriate dataset representations.
- Generate metadata.
- Add relevant information to the Analytical Knowledge System.

Conceptually:

```
Excel Workbook
       ↓
Read Workbook
       ↓
Inspect All Sheets
       ↓
Structure Detection
       ↓
Header Detection
       ↓
Data Type Detection
       ↓
Tabular Data Detection
       ↓
Dataset Creation
       ↓
Metadata
       ↓
Analytical Knowledge
```

## 13. Excel Sheet Content Classification

Not every Excel sheet necessarily contains analytical data.

A workbook could contain:

```
employees.xlsx
│
├── Employees
│   └── Tabular data
│
├── Departments
│   └── Tabular data
│
├── Instructions
│   └── Text/instructions
│
└── Dashboard
    └── Presentation/formatting
```

The ingestion system should identify the nature of each sheet.

For example:

- Employees → Structured Dataset
- Departments → Structured Dataset
- Instructions → Text/Knowledge
- Dashboard → Non-tabular content

The original workbook is still preserved.

This classification only determines how the content is represented and used internally.

## 14. Excel Header Detection

The system will automatically detect headers.

For example:

```text
Employee ID | Name | Department | Salary
001         | John | HR         | 50000
002         | Alex | IT         | 70000
```

The system should identify:
- Employee ID
- Name
- Department
- Salary

as the column headers.

Header detection should be part of the ingestion process rather than requiring the user to manually configure every dataset.

## 15. Excel Data Type Detection

The system will automatically identify data types.

For example:

- employee_id → Integer/String
- name        → String
- salary      → Numeric
- joining_date → Date
- department  → Categorical/String

This information becomes part of the dataset metadata and helps analytical agents understand how the data can be queried and analyzed.

## 16. Word Processing

Word documents will be processed as structured documents rather than simply being converted into one large text block.

The system will preserve:

```
Word Document
│
├── Headings
├── Paragraphs
├── Lists
└── Tables
```

The processing pipeline will:

- Extract text.
- Preserve document structure.
- Preserve headings and sections.
- Extract tables.
- Identify structured information where possible.
- Create knowledge representations for textual information.

Conceptually:

```
DOCX
│
├── Textual Content
│      ↓
│   Knowledge / RAG
│
└── Tables
       ↓
   Structured Dataset
```

## 17. PDF Processing

Version 1 will support:

- Text extraction
- Table extraction

Version 1 will not process images or scanned documents.

Therefore:

```
PDF
│
├── Text       ✓ V1
├── Tables     ✓ V1
└── Images     ✗ V1
```

Image/scanned-document processing is planned for Version 3.

Version 3 may introduce:

```
PDF
│
├── Text
├── Tables
└── Images / OCR
```

## 18. Structured and Unstructured Content

The system will not treat every document as purely unstructured RAG content.

Whenever structured information can be extracted from an unstructured document, the system should extract it.

For example:

```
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

Similarly:

```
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

This allows the analytical agents to perform calculations on extracted tables while still using document text as knowledge.

## 19. General Dataset Abstraction

Regardless of the original source, the system will use a common Dataset abstraction.

Examples:

```
Excel
  ↓
Dataset

Word Table
  ↓
Dataset

PDF Table
  ↓
Dataset
```

Conceptually:

```
Data Source
     ↓
Ingestion
     ↓
Dataset
│
├── Source Information
├── Original Data Reference
├── Structured Representation
├── Metadata
├── Profile
└── Knowledge References
```

This allows the agents to work with a consistent concept instead of requiring completely different analytical interfaces for every file type.

## 20. Original File Preservation

Every uploaded dataset/file will be stored.

The original user-provided file must remain preserved.

The ingestion system must not modify the original data.

Conceptually:

```
Original File
     │
     ├── Preserved
     │
     └── Processing
             ↓
       Analytical Representation
```

This ensures that the original user data can be retained for future operations such as reprocessing or additional RAG operations.

## 21. Immutable Original Data

A core architectural rule is:

The system must not modify the original data provided by the user.

If cleaning or transformation is required, it should happen on a separate working or derived representation.

Example:

```
Original Dataset
      │
      ├── READ ONLY
      │
      └── Derived / Working Dataset
              │
              └── Cleaning / Transformation
```

The original dataset remains unchanged.

## 22. Data Cleaning

Automatic modification of the user's original data will not be performed.

If an analysis requires cleaning or transformation, the system can create a separate derived representation.

Example:

```
Original Data
      │
      ├── Preserved
      │
      └── Working Representation
              │
              ├── Cleaning
              ├── Normalization
              └── Transformation
```

The exact implementation of derived datasets will be finalized later.

## 23. Automatic Data Profiling

After successful ingestion, structured datasets will be automatically profiled.

The profile can include information such as:

```
Dataset
│
├── Row Count
├── Column Count
├── Column Names
├── Data Types
├── Missing Values
├── Unique Values
├── Basic Statistics
├── Potential Duplicates
├── Date Ranges
└── Other Structural Information
```

The exact profiling schema will be finalized during the detailed processing architecture phase.

## 24. Dataset Metadata

Metadata is generated as part of the ingestion process.

Example metadata:

```
Dataset
│
├── Dataset Name
├── Source File
├── File Type
├── File Size
├── Sheet / Section
├── Row Count
├── Column Information
├── Data Types
├── Missing Value Information
├── Structural Information
└── Relationships
```

The metadata becomes part of the Analytical Knowledge System.

## 25. Analytical Knowledge Integration

After processing, dataset metadata and relevant analytical information are added to the Analytical Knowledge System.

Conceptually:

```
File
 ↓
Processing
 ↓
Dataset
 ↓
Profiling
 ↓
Metadata
 ↓
Analytical Knowledge System
```

The Analytical Knowledge System therefore maintains knowledge about the current analytical environment.

## 26. RAG Representation

Uploaded datasets will be stored so that the system can later perform RAG-related operations against them when required.

For active datasets, the system can maintain the relevant knowledge/RAG representation.

Conceptually:

```
Active Dataset
│
├── Original Data
├── Metadata
├── Profile
└── Knowledge / RAG Representation
```

The RAG representation is not a replacement for the actual dataset.

It is a knowledge/retrieval representation that allows relevant information to be retrieved when needed.

## 27. Active and Passive Dataset Processing

The system already maintains:

```
Chat Dataset Storage
│
├── Active Dataset Bucket
└── Passive Dataset Bucket
```

For active datasets, the system maintains the analytical representations needed for ongoing analysis and retrieval.

For passive datasets, the dataset remains stored but is not actively used for normal analysis.

The exact lifecycle of metadata and RAG representations when moving between buckets will be finalized as part of the dataset lifecycle implementation.

## 28. Permanent Deletion

If the user manually deletes a dataset, the system permanently removes that dataset from the system's own database/storage.

Conceptually:

```
Dataset
   ↓
User selects Delete
   ↓
Permanent Deletion
   ↓
Removed from System Storage
```

This is different from moving a dataset to the passive bucket.

## 29. Dataset Activation

A newly and successfully processed dataset automatically becomes active.

```
New Dataset
     ↓
Processing
     ↓
Successful
     ↓
ACTIVE
```

The active dataset is therefore immediately available for analytical operations.

If the user later says:

"Don't use this dataset."

the dataset moves to:

`ACTIVE → PASSIVE`

## 30. Large File Strategy

Version 1 will use reasonable system limits once those limits are decided.

However, the architecture should remain capable of handling larger datasets in future versions.

The system should avoid assuming that every dataset can always be loaded completely into the LLM context.

Conceptually:

```
Small Dataset
     ↓
Efficient Processing

Large Dataset
     ↓
Optimized Processing
     ↓
Relevant Data Retrieval
```

The exact large-file implementation will be finalized later.

## 31. Error Handling

The ingestion system will include explicit error handling.

Conceptually:

```
Upload
  ↓
Validation
  ↓
Processing
  ↓
 ┌───────────────┐
 │               │
Success         Error
 │               │
 ↓               ↓
Ready        Error Handler
                 │
                 ├── User-friendly message
                 ├── Internal logging
                 └── Retry where possible
```

The user should receive a clear explanation of what went wrong.

Technical stack traces and internal implementation details should not be exposed directly to the user.

## 32. Processing Retry

Where an ingestion or processing failure is recoverable, the system should provide a retry mechanism.

Example:

`report.pdf`

Processing failed.

Reason:
Unable to extract table information.

[Retry]
[Remove Dataset]

The exact retry architecture will be finalized later.

## 33. User/Data Isolation

Dataset processing must respect the existing account and chat ownership architecture.

A user's datasets must not become accessible to another user's account.

Likewise, a dataset belonging to one chat must not automatically become available to another chat.

Conceptually:

```
User A
│
└── Chat A
    └── Dataset A

User B
│
└── Chat B
    └── Dataset B
```

Dataset access must remain scoped to the appropriate user and chat.

## 34. LLM Data Flow

The LLM should not receive the complete contents of every dataset by default.

Instead, the primary information supplied to the LLM will come from:

User Request + Memory + Relevant Analytical Knowledge

The actual dataset remains in the data-processing/analytical execution layer.

Conceptually:

```
User Request
      │
      ▼
Supervisor
      │
      ├── Memory
      │
      └── Analytical Knowledge
              │
              ├── Dataset Metadata
              ├── Analytical State
              ├── Relevant Knowledge
              └── RAG Results
      │
      ▼
Analytical Operation
      │
      ▼
Actual Dataset
      │
      ▼
Result
      │
      ▼
LLM Interpretation
      │
      ▼
Final Response
```

This prevents unnecessary raw data from being inserted directly into LLM context.

## 35. Complete V1 Ingestion Pipeline

The complete high-level V1 pipeline is:

```
                         USER
                           │
                           ▼
                    Chat Interface
                           │
                           │
                       "+" Button
                           │
                           ▼
                    File Explorer
                           │
                           ▼
                 Select One/Multiple Files
                           │
                           ▼
                    File Attachment
                           │
                           ▼
                     User Message
                           │
                           ▼
                   Upload Controller
                           │
                           ▼
                    File Validation
                           │
                           ▼
                  File Type Detection
                           │
              ┌────────────┼────────────┐
              │            │            │
              ▼            ▼            ▼
           Excel         Word         PDF
              │            │            │
              ▼            ▼            ▼
          Processor     Processor     Processor
              │            │            │
              └────────────┼────────────┘
                           ▼
                  Content Extraction
                           │
                           ▼
                 Structure Detection
                           │
                  ┌────────┴────────┐
                  │                 │
                  ▼                 ▼
          Structured Content   Unstructured Content
                  │                 │
                  ▼                 ▼
           Dataset Creation    Knowledge Creation
                  │                 │
                  ▼                 ▼
              Profiling             RAG
                  │                 │
                  └────────┬────────┘
                           ▼
                    Metadata Creation
                           │
                           ▼
              Analytical Knowledge System
                           │
                           ▼
                    Analytical State
                           │
                           ▼
                    ACTIVE DATASET
                           │
                           ▼
                    Ready for Analysis
                           │
                           ▼
                      Supervisor
                           │
                 ┌─────────┴─────────┐
                 │                   │
          User Instruction       No Instruction
                 │                   │
                 ▼                   ▼
          Requested Analysis    Global Memory
                                     │
                                     ▼
                              Analysis Recommendations
```

## 36. Processing Architecture by File Type

The V1 processing architecture can be summarized as:

```
                    FILE
                     │
             ┌───────┼───────┐
             │       │       │
             ▼       ▼       ▼
          Excel    Word     PDF
             │       │       │
             │       │       ├── Text
             │       │       └── Tables
             │       │
             │       ├── Text
             │       ├── Structure
             │       └── Tables
             │
             ├── Workbook
             ├── Sheets
             ├── Headers
             └── Data Types
                     │
                     ▼
              Content Classification
                     │
              ┌──────┴──────┐
              │             │
              ▼             ▼
         Structured     Unstructured
              │             │
              ▼             ▼
          Dataset        Knowledge
              │             │
              └──────┬──────┘
                     ▼
              Analytical Knowledge
```

## 37. V1 Scope

**Included**
- Multiple file uploads
- File upload through the + button
- File Explorer selection
- Uploading files at any point in a chat
- Excel processing
- Multiple Excel sheets
- Automatic sheet inspection
- Header detection
- Data type detection
- Tabular-data detection
- Word text extraction
- Word structure preservation
- Word table extraction
- PDF text extraction
- PDF table extraction
- Structured data extraction from documents
- Generic Dataset abstraction
- Original file preservation
- Automatic profiling
- Metadata generation
- Analytical Knowledge integration
- Active Dataset management
- Passive Dataset management
- RAG-ready dataset storage
- Processing status UI
- Error handling
- Retry capability
- Dynamic context management
- User/account/chat data isolation

## 38. Not Included in Initial V1 Scope

The following are intentionally deferred:

- Drag-and-drop upload
- Fixed maximum file size
- Fixed maximum number of files
- Database data sources
- Additional external data sources
- Image processing
- OCR for scanned PDFs
- Advanced PDF image understanding

Image and OCR processing are currently planned for Version 3.

Database and additional external sources can be introduced in future versions.

## 39. Core Architectural Principles

The Data Ingestion & Processing Architecture follows these principles:

- The user experience should feel familiar, similar to ChatGPT and Gemini.
- Users can upload files at any point in a chat.
- Users can upload multiple files simultaneously.
- Files are submitted through the chat interface using the + button.
- A file is analyzed when the message containing it is submitted.
- The system analyzes the complete file before processing the user's requested analysis.
- If no analytical instruction is provided, the Supervisor can recommend analyses using Global Memory and the available analytical context.
- All Excel sheets are automatically inspected.
- Excel workbooks retain their overall identity while individual sheets remain separately addressable.
- Headers and data types are detected automatically.
- Word structure and tables are preserved/extracted.
- V1 PDF processing supports text and tables but not images.
- Structured information should be extracted from unstructured documents whenever possible.
- All supported sources use a common Dataset abstraction.
- Original user data is never modified.
- Cleaning and transformations occur on derived/working representations when required.
- Every uploaded dataset is stored.
- Active datasets maintain the analytical representations required for ongoing use.
- Passive datasets are retained but excluded from normal analysis.
- Deleted datasets are permanently removed from the system's storage.
- Metadata is integrated into the Analytical Knowledge System.
- Datasets are not blindly inserted into LLM context.
- Memory and Analytical Knowledge provide context to the LLM.
- The actual dataset remains available to the analytical execution layer.
- The system dynamically manages context as the number of datasets increases.
- Processing progress is visible to the user.
- Errors are handled explicitly and presented in a user-friendly manner.
- User and chat-level dataset isolation is enforced.
- The architecture uses a generic Data Source abstraction for future extensibility.

## 40. Deferred Technical Decisions

The following technical implementation decisions will be finalized later:

- Exact Excel processing library
- Exact Word processing library
- Exact PDF processing library
- Dataframe/query engine
- Dataset storage format
- Dataset database schema
- Metadata schema
- Profiling implementation
- Structured-data execution engine
- Derived/working dataset implementation
- RAG storage implementation
- Chunking strategy
- Embedding strategy
- Vector database
- Large-file processing strategy
- Context-management implementation
- Processing queue/background-job architecture
- Cloud storage technology
- Local storage technology
- Detailed security implementation
- Exact MCP integration
- Exact limits for file size
- Exact limits, if any, for total files/datasets
