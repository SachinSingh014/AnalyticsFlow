# AnalyticsFlow — Multi-Agent Data Analysis System

> **Part of AVY** · *Ask analytical questions in plain English. Get verified Python computations, interactive insights, charts, and executive Word reports—grounded strictly in your spreadsheets, CSVs, and documents.*

AnalyticsFlow is a full-stack, multi-agent AI data analyst built on **LangGraph**, **FastAPI**, and **React** that eliminates spreadsheet guesswork and LLM math hallucinations by separating **LLM orchestration** from **deterministic code execution**. Upload tabular datasets or unstructured documents, chat across multi-turn sessions, and generate publication-ready visualizations and reports automatically.

---

## 💡 Motivation & Lessons Learned

### Why I Built AnalyticsFlow (V1)

1. **Simplifying Traditional Data Analysis:** Traditional analysis forces users to juggle Excel, Python, SQL, statistical libraries, and visualization software just to answer a single question. AnalyticsFlow unifies these workflows behind a single conversational interface.
2. **Overcoming General-Purpose Chatbot Limitations:** Standard AI chatbots suffer from arithmetic hallucinations, context loss during long workflows, inconsistent outputs, limited control over execution, and difficulty verifying results. AnalyticsFlow solves this with specialized agents, controlled Python/SQL execution, a structured analytical whiteboard, and independent validation.
3. **Intelligent Context & Memory Management:** Real-world analysis is iterative—users tweak filters, compare metrics, switch chart types, and ask follow-up questions. Combining **Global Memory**, **Rolling Memory**, **Sliding Window Memory**, and the **Analytical Whiteboard** preserves continuity across multi-turn investigations without bloating the LLM's context window.
4. **Making Data Analysis Accessible:** Users without deep programming or statistical expertise can explore datasets, uncover insights, create visualizations, and generate professional Word reports from one workspace.
5. **Privacy, Flexibility & User Control:** Designed to support both local and API-based LLM execution, giving users control over data privacy, model selection, compute resources, and operational costs.

### Key Technical Challenges Solved
* **Bridging Fuzzy Language to Strict Schemas:** Users say *"hackathon data"* or *"accuracy"*, whereas files are named `ai_hackathon_metrics.csv` with column `accuracy_score`. Introducing a dedicated **Context Hydrator** with MongoDB alias registries and token-overlap matching solved schema lookup without burdening the Supervisor.
* **Isolating Untrusted LLM-Generated Code:** Running LLM-generated Pandas code inside `subprocess` sandboxes with 30-second timeouts, sanitized prose stripping, and an automated 2-retry `stderr` correction loop prevented crashes and recovered cleanly from syntax/column errors.
* **Surviving Rate Limits & Tool Glitches:** High-reasoning supervisor loops on Groq (`openai/gpt-oss-120b`) can hit `429` limits or occasional structured-output hiccups. Isolating per-agent API keys in `.env` and feeding tool errors back onto the Supervisor's whiteboard enabled **self-healing retries** without user intervention.
* **Local-First Observability:** Instead of relying on cloud tracing platforms in V1, custom `@capture_event` decorators and Python `contextvars` capture full request/span waterfalls locally into `logs/traces/` for transparent debugging.

---

## 🎥 Visual Demo

<!-- TODO: Replace this placeholder with your screen recording, GIF, or screenshots -->
> **[Insert Demo Video / GIF Here]**
>
> *Recommended preview: Uploading a dataset → streaming multi-agent progress → generating a Matplotlib chart & downloadable `.docx` report.*

---

## 🛠️ Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | ![React](https://img.shields.io/badge/React_19-20232A?style=flat&logo=react&logoColor=61DAFB) ![TypeScript](https://img.shields.io/badge/TypeScript-007ACC?style=flat&logo=typescript&logoColor=white) ![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat&logo=vite&logoColor=white) ![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=flat&logo=tailwind-css&logoColor=white) `React Router v7` · `Recharts` · `Lucide React` · `React Markdown` |
| **Backend & API** | ![Python](https://img.shields.io/badge/Python_3.13-3776AB?style=flat&logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white) `Uvicorn` · `Pydantic v2` · `Server-Sent Events (SSE)` |
| **Multi-Agent Orchestration** | `LangGraph` · `LangChain` (`langchain-core`, `langchain-community`, `langchain-groq`) |
| **LLMs (Groq LPU)** | `openai/gpt-oss-120b` · `openai/gpt-oss-20b` · `qwen/qwen3.8-27b` |
| **Memory & Databases** | ![MongoDB](https://img.shields.io/badge/MongoDB-4EA94B?style=flat&logo=mongodb&logoColor=white) ![Redis](https://img.shields.io/badge/Redis-DC382D?style=flat&logo=redis&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat&logo=sqlite&logoColor=white) ![Qdrant](https://img.shields.io/badge/Qdrant-DC244C?style=flat) |
| **RAG & Embeddings** | `LlamaIndex` · `Sentence-Transformers` (`BAAI/bge-m3`) · `PyTorch` · `unstructured[pdf]` |
| **Analytics & Reporting** | `Pandas` · `NumPy` · `OpenPyXL` · `Matplotlib` · `python-docx` · `DuckDuckGo Search` |
| **Testing & Linting** | `Pytest` · `Oxlint` |

---

## ✨ Key Features

* **Supervisor-Led Multi-Agent Workflow (LangGraph):** 11 specialized nodes—including an **Interaction Gatekeeper**, **Context Hydrator**, **Supervisor**, **Data Strategist**, **Code Executor**, **Semantic Retriever**, **Chart Tool**, **Report Agent**, **Memory Manager**, **Validator**, and **Response Formatter**—communicate via strict Pydantic JSON envelopes.
* **Sandboxed Deterministic Computation & Reporting:** The Code Executor generates Python/Pandas scripts, runs them inside an isolated subprocess (30-second timeout with up to 2 self-correction retries), and hands verified facts to deterministic **Matplotlib** (`scratch/charts/*.png`) and **python-docx** (`scratch/reports/*.docx`) generators.
* **Hybrid Document Ingestion & Local RAG:** Supports `.csv`, `.xlsx`, `.xls`, `.pdf`, `.doc`, `.docx`, and `.txt` uploads with **SHA-256 duplicate rejection**, **SQLite** metadata catalog, **`BAAI/bge-m3`** embeddings, **Qdrant** local vector storage, and a **Data Library** modal in the UI.
* **3-Layer Persistent Memory & Fuzzy Hydration:**
  * **Layer 1 (Working State):** Redis whiteboard checkpointer (24h TTL) tracking goals, active datasets, and established facts.
  * **Layer 2 (Session Context):** MongoDB `chat_history` + sliding window & rolling summaries for multi-turn pronoun/context continuity.
  * **Layer 3 (Global Memory):** MongoDB `global_memory` storing persistent user formatting and domain preferences without destructive overwrites.
* **Real-Time SSE Streaming & Local Observability:** FastAPI streams live agent status updates and whiteboard context to the React UI via Server-Sent Events, while `@capture_event` trace/span middleware logs structured JSON execution waterfalls locally to `logs/traces/`.

---

## 🏗️ Architecture Overview

```text
User Prompt
    │
    ▼
[Interaction Agent] ──(Out-of-Domain)──▶ [Response Formatter] ──▶ END
    │ (Analytical Goal)
    ▼
[Context Hydrator] ──(Fuzzy Alias & Schema Lookup via MongoDB)
    │
    ▼
[Supervisor Agent] ◀─────────────────────────────────────────┐
    ├──▶ [Data Strategist]    (Exploratory analysis plans)   │
    ├──▶ [Code Executor]      (Sandboxed Pandas subprocess)──┤
    ├──▶ [Semantic Retriever] (Qdrant + LlamaIndex RAG)──────┤
    ├──▶ [Chart Tool]         (Deterministic Matplotlib PNG)─┤
    ├──▶ [Report Agent]       (11-section python-docx)───────┤
    ├──▶ [Memory Manager]     (Global preferences upsert)────┤
    ├──▶ [Validation Agent]   (Quality gate)─────────────────┘
    │
    ▼ (Task Complete)
[Response Formatter] ──▶ Final Answer + Charts + Reports
```

### Repository Structure

```plaintext
DataAnalysisAgent/
├── main.py                  # LangGraph workflow builder & interactive CLI
├── config.json              # Per-agent model, temperature, and token configuration
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variable template
├── src/
│   ├── api/server.py        # FastAPI server, SSE /api/chat, /api/upload, /api/datasets
│   ├── agents/              # LangGraph agent nodes & system prompts
│   ├── core/                # Config loader, DB singletons, metadata loader, trace middleware
│   ├── memory/              # Checkpointer (Redis), chat history, sliding window, global store
│   ├── schemas/             # Pydantic state models & strict inter-agent JSON envelopes
│   └── tools/               # Deterministic Matplotlib & python-docx tools
├── data_ingestion/          # Loaders, chunking, BAAI/bge-m3 embeddings, Qdrant & Pytest suite
├── frontend/                # React 19 + TypeScript + Vite + Tailwind CSS web application
└── scripts/                 # Demo seeders and SQLite-to-MongoDB metadata sync utilities
```

---

## 🚀 Getting Started

### Prerequisites

* **Python 3.13+**
* **Node.js 18+** & **npm**
* **MongoDB** running locally on `localhost:27017`
* **Redis** running locally on `localhost:6379`
* **Groq API Key(s)** from [console.groq.com](https://console.groq.com)

### 1. Clone the Repository

```bash
git clone https://github.com/SachinSingh014/DataAnalysisAgent.git
cd DataAnalysisAgent
```

### 2. Backend Setup

Create a virtual environment and install Python dependencies:

```bash
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and add your Groq API key(s) and database settings:

```bash
# Windows (PowerShell)
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```

> **Tip:** You can assign the same Groq key to all agent variables or use separate keys per agent (`GROQ_API_KEY_INTERACTION`, `GROQ_API_KEY_SUPERVISOR`, `GROQ_API_KEY_CODE_EXECUTOR`, etc.) to isolate rate limits.

### 4. Frontend Setup

```bash
cd frontend
npm install
cd ..
```

### 5. Run the Application Locally

Start **MongoDB** and **Redis**, then run the backend and frontend in separate terminals:

**Terminal 1 — FastAPI Backend (`http://localhost:8000`):**
```bash
python -m src.api.server
```

**Terminal 2 — React Frontend (`http://localhost:5173`):**
```bash
cd frontend
npm run dev
```

Open **`http://localhost:5173`** in your browser.

*(Optional)* **Run in Interactive CLI Mode:**
```bash
python main.py
```

---

## 💻 Usage

### Web Workspace
1. Click **Upload** in the chat composer to ingest a `.csv`, `.xlsx`, `.pdf`, `.docx`, or `.txt` file.
2. Open the **Data Library** from the sidebar to inspect all uploaded datasets, file types, and indexed chunk counts.
3. Ask natural language questions—even using fuzzy dataset or column names:
   * *"What can you tell me about the hackathon data?"*
   * *"Calculate average accuracy by model type and generate a bar chart."*
   * *"Generate a formal Word report summarizing Q3 sales performance."*
   * *"From now on, always present comparisons in tables."* (saved automatically to Global Memory)

### API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/chat` | Streams real-time agent status, whiteboard updates, and final answer via SSE |
| `POST` | `/api/upload` | Uploads, deduplicates, chunks, embeds, and indexes a dataset into Qdrant & MongoDB |
| `GET` | `/api/datasets` | Lists all ingested datasets and metadata from MongoDB |
| `GET` | `/api/chat/sessions/{user_id}` | Lists chat sessions for a user |
| `GET` | `/api/chat/{session_id}` | Returns session message history and latest Redis whiteboard state |
| `GET` / `POST` | `/api/config` | Reads or updates runtime agent/model configuration (`config.json`) |
| `GET` | `/charts/{filename}` | Serves generated Matplotlib chart PNGs |

**Example SSE Chat Request (`curl`):**
```bash
curl -N -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_sachin_7749",
    "message": "Calculate average revenue by sales rep and generate a bar chart",
    "session_id": "demo_session_1"
  }'
```

### Running Tests

Run the isolated RAG & ingestion test suite (no external LLM API calls required):
```bash
pytest data_ingestion/tests/
```

---

## 🗺️ Roadmap: V1 to V2 & Future Extensions

AnalyticsFlow is currently at **V1** (local modular architecture). Below is the planned progression for **V2** and beyond.

### 1. Major V2 Upgrades

| Feature | V1 (Current) | Planned V2 |
| :--- | :--- | :--- |
| **Evaluation** | Independent Validation Agent (stubbed gate) | **DeepEval**-based evaluation framework |
| **Global Memory** | Structured JSON records in NoSQL (MongoDB) | **Knowledge graph**-based memory |
| **Deployment** | Locally installed application | Hosted / cloud-based application |
| **Observability** | Local Trace & Span JSON event logging | Advanced monitoring & performance evaluation |
| **Data Sources** | Uploaded documents and local datasets | Additional database, API & cloud integrations |

### 2. DeepEval Integration (Systematic LLM-as-a-Judge)
V2 plans to replace the informal validation stub with **DeepEval** to systematically evaluate response quality and reliability across:
* **Faithfulness:** Whether responses are strictly supported by computed/retrieved evidence.
* **Answer Relevancy:** Whether the response directly addresses the user's actual question.
* **Hallucination Detection:** Whether the model introduces unsupported numbers or claims.
* **Contextual Precision & Contextual Recall:** Whether RAG retrieval surfaces relevant chunks without missing critical evidence.
* **Task Completion & Tool Correctness:** Whether the agents fulfilled the analytical objective and chose the right tools.

### 3. Knowledge Graph-Based Memory
In V1, Global Memory stores isolated JSON records in MongoDB (e.g., `{"memory_key": "chart_style", "memory_value": "Always use pie charts."}`).
In V2, memory will evolve to understand **relationships between stored facts, preferences, datasets, and domain rules** (e.g., evaluating **Neo4j** as the graph store) to enable:
* Intelligent relationship discovery and context-aware retrieval
* Conflict resolution and consolidation of related memories
* Deeper cross-session personalization

### 4. Stronger Guardrails & Security Evaluation
Several foundational guardrails already exist in V1 (domain gating, subprocess sandboxing, Pydantic envelopes, SHA-256 deduplication, category-enforced memory writes). V2 aims to strengthen and systematically test all security layers:

| Guardrail | Purpose |
| :--- | :--- |
| **Prompt Injection Detection** | Prevent malicious instructions from manipulating agent behavior. |
| **PII Leakage Detection** | Prevent unintended disclosure of sensitive personal or business data. |
| **Tool Execution Safety** | Restrict unauthorized computational or filesystem operations. |
| **Memory Poisoning Prevention** | Prevent incorrect or malicious information from entering persistent memory. |
| **Output Validation** | Ensure responses satisfy defined schemas, facts, and formatting constraints. |
| **Domain Boundary Enforcement** | Keep AnalyticsFlow focused strictly on analytical tasks. |
| **Data Access Control** | Prevent unauthorized access across datasets and user sessions. |

### 5. V1 Stabilization & Additional Future Extensions
* [ ] **Parallel Supervisor Execution:** Enable LangGraph fan-out to run multiple agents (e.g., `code_executor` and `semantic_retriever`) concurrently with circuit-breaker retry caps.
* [ ] **Settings UI Wiring & Local Ollama Support:** Complete API-key management, dynamic model refreshing, enforced `web_search_enabled` toggle, and local Ollama execution.
* [ ] **MCP (Model Context Protocol) Integration:** Standardize external tool discovery and invocation.
* [ ] **Hybrid Retrieval & Reranking:** Combine dense vector search with keyword/BM25 scoring and cross-encoder reranking.
* [ ] **Advanced Observability (LangSmith):** Optional cloud trace/evaluation telemetry alongside local logging.
* [ ] **Database & Cloud Data-Source Integrations:** Direct connectors for external SQL databases, warehouses, and cloud storage.
* [ ] **Authentication & Multi-User Support:** Role-based user accounts, session isolation, and CLI session resume.
* [ ] **Advanced Visualization Capabilities:** Richer interactive chart types and multi-series dashboarding.
* [ ] **Latency & Token-Cost Optimization:** Smarter model tiering, caching, and prompt compression.
* [ ] **Docker-Based Deployment & CI/CD:** Containerized builds, hosted cloud deployment, and automated test pipelines.
