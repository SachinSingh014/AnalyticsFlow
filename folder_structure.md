Given the architecture we just locked in, here is the professional, production-grade Python folder structure for your V1 backend.

## The Root Structure

```plaintext
multi_agent_v1/
├── src/
│   ├── api/                 # API endpoints (FastAPI/Flask)
│   ├── agents/              # LLM prompts, agent logic, and routing
│   ├── tools/               # The 9 Python backend functions
│   ├── memory/              # Layer 1, 2, and 3 logic
│   ├── core/                # Middleware, state, and configs
│   └── schemas/             # Pydantic models for JSON Envelopes
├── data/
│   ├── uploads/             # Raw Excel, CSV, PDF, Word files
│   └── vector_store/        # Local ChromaDB/FAISS files
├── logs/
│   └── traces/              # Where the .jsonl middleware logs live
├── .env                     # API keys (OpenAI/Anthropic, etc.)
├── requirements.txt         # Dependencies (Pandas, DuckDB, FastAPI, etc.)
└── main.py                  # The entry point that starts the server
```

## Deep Dive into the `src/` Directory
This is where the actual engineering happens. Here is how you should organize the internal modules.

### 1. `src/agents/` (The Brains)
Keep the agent definitions extremely lightweight. They should contain little more than the system prompts and the API call to the LLM.

- `__init__.py`
- `interaction.py`
- `supervisor.py`
- `code_executor.py`
- `semantic_retriever.py`
- `validation.py`
- `...` *(and the rest of the 9 agents)*
- `prompts/` *(Folder storing the raw text files for system instructions)*

### 2. `src/tools/` (The Muscle)
This folder holds the actual Python code that does the heavy lifting. No LLM API calls should exist in this folder.

- `__init__.py`
- **`sandbox/`**
  - `python_executor.py` *(Runs the Pandas code safely)*
  - `sql_executor.py` *(Runs the DuckDB queries)*
- **`retrieval/`**
  - `vector_search.py` *(Searches the local vector store)*
  - `document_reader.py` *(Reads full PDF/Word pages)*
- **`visualization/`**
  - `chart_generator.py` *(Matplotlib/Plotly scripts)*
- **`reporting/`**
  - `word_exporter.py` *(python-docx logic)*

### 3. `src/schemas/` (The Contracts)
This is the most important folder for system stability. You use Pydantic here to define the exact JSON Envelopes the agents use to talk to each other and the tools.

- `__init__.py`
- `envelopes.py` *(Defines AgentToAgentPayload, ToolCallPayload)*
- `state_models.py` *(Defines the exact structure of the JSON Whiteboard)*

### 4. `src/memory/` (The Context Managers)
This folder manages the three distinct memory layers we discussed.

- `__init__.py`
- `sliding_window.py` *(Layer 1: The collections.deque FIFO logic)*
- `rolling_summary.py` *(Layer 2: The async summarizer task)*
- `global_store.py` *(Layer 3: The NoSQL/SQLite connection to user preferences)*

### 5. `src/core/` (The Plumbing)
This holds the foundational backend systems that govern the application.

- `__init__.py`
- `middleware.py` *(The @capture_event trace and span decorators)*
- `whiteboard.py` *(The active Analytical State manager)*
- `config.py` *(Loads environment variables and system settings)*

---

## The Development Workflow
With this structure, building the system becomes highly systematic:

- When you want to add a new rule to the Supervisor, you only touch `src/agents/supervisor.py`.
- When you want to fix a bug in how Excel files are read, you only touch `src/tools/sandbox/python_executor.py`.
- When you want to change the format of the Agent-to-Agent messages, you only touch `src/schemas/envelopes.py`.

This completely isolates the LLM unpredictability from your hard backend logic, keeping the application scalable and easy to test.
