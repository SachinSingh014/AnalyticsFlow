# AI Configuration Page — Finalized Requirements

## 1. Overview

The Data Analyst system will support both **local LLM execution** and **API-based LLM execution**.

The AI Configuration page will provide a unified interface through which users can configure how the system's predefined agents use AI models.

The core principle is:

> **The agent architecture is predefined by the system, while users can configure the AI models and generation parameters used by those agents.**

Users should not need to understand the underlying implementation of different LLM providers or local runtimes.

---

# 2. Supported AI Execution Modes

The system will support two primary execution modes.

## 2.1 Local LLM Mode

Users can run the system using an LLM running on their own machine.

Example:

```text
User
  ↓
Data Analyst Application
  ↓
Local LLM Runtime
  ↓
Agent System
```

The initial local-runtime target can be **Ollama**, with the architecture designed so that additional local runtimes can be supported later.

The interface should make local setup as seamless as possible.

The user should ideally be able to:

* Detect the local runtime automatically
* See whether the runtime is connected
* Retrieve available models
* Select a model
* Test the connection
* Refresh the available model list

Example:

```text
Runtime
[ Ollama ]

Connection
● Auto Detect
○ Custom Endpoint

Status
✓ Connected

Available Models
────────────────────
Qwen 3 14B
Qwen 3 Coder
Llama ...
Gemma ...

[Refresh Models]
[Test Connection]
```

---

# 3. API-Based LLM Mode

The system will also support cloud/API-based LLM providers.

The user can select a provider and configure its credentials.

Example:

```text
AI Provider
[ OpenAI ]

API Key
[ ••••••••••••••••••• ]

[Validate API Key]

Available Models
────────────────────
Model A
Model B
Model C
```

The same concept should apply to other supported providers.

Potential providers include:

* OpenAI
* Anthropic
* Google
* Other/Custom API providers

The exact provider list is **not finalized yet**.

The important requirement is that the underlying agent system should remain independent of the selected provider.

---

# 4. Unified AI Configuration

The application should provide one consistent AI configuration experience regardless of whether the user is using:

* A local LLM
* A cloud LLM API
* A future supported provider

The agents should not directly depend on a specific provider.

Conceptually:

```text
                    Agent
                      │
                      ▼
                LLM Gateway
                      │
          ┌───────────┼───────────┐
          ▼           ▼           ▼
       Ollama       OpenAI     Anthropic
       Adapter      Adapter      Adapter
          │           │           │
          ▼           ▼           ▼
       Local        Cloud        Cloud
       Model         API           API
```

The provider abstraction is an architectural concept that will allow the same agent system to work across different AI providers.

---

# 5. Predefined Agent Architecture

The system is specifically designed as a **Data Analyst multi-agent system**.

The agents will be predefined by the system developers.

Users will **not** be expected to create arbitrary agents or redesign the fundamental agent architecture.

Example predefined agents may include:

```text
Supervisor
Data Profiler
SQL Analyst
Python Analyst
Statistical Analyst
Visualization Agent
Forecasting Agent
Verification Agent
```

The exact list of agents is **not finalized yet**.

The system will control:

* Agent definitions
* Agent responsibilities
* Agent capabilities
* Available tools
* Agent communication
* Orchestration rules
* Verification behavior
* Agent spawning rules

Users configure the agents rather than creating the underlying architecture.

---

# 6. Agent Configuration

Every predefined agent will have its own configuration section.

Each agent will expose at least the following settings:

### Model

The user can select which available LLM model the agent should use.

Example:

```text
Model
[ Qwen 3 14B ▼ ]
```

The available models will depend on the selected AI provider/runtime.

---

### Temperature

Each agent will have its own temperature configuration.

Example:

```text
Temperature
[ 0.1 ]
```

The system will provide a sensible default value for every agent.

Users can modify the value when required.

Different agents may have different recommended temperatures.

For example:

```text
Supervisor       → 0.1
SQL Analyst      → 0.0
Python Analyst   → 0.1
Visualization    → 0.2
Report Generator → 0.4
```

These example values are illustrative and are **not yet finalized**.

---

### Max Completion Tokens

Each agent will also have its own maximum completion token setting.

Example:

```text
Max Completion Tokens
[ 4096 ]
```

The system will provide a default value for every agent.

Users can modify the value according to their requirements and the capabilities of the selected model.

---

# 7. Default Agent Configuration

The system will ship with a **default configuration defined by the developers**.

Users should be able to start using the system without manually configuring every agent.

Example:

```text
Default Configuration
────────────────────────────

Supervisor
Model: GPT-5.6 Luna
Temperature: 0.1
Max Completion Tokens: 4096

SQL Analyst
Model: GPT-5.6 Luna
Temperature: 0.0
Max Completion Tokens: 4096

Python Analyst
Model: GPT-5.6 Luna
Temperature: 0.1
Max Completion Tokens: 8192

Verifier
Model: GPT-5.6 Luna
Temperature: 0.0
Max Completion Tokens: 4096
```

The actual models and values will be determined later.

The default configuration should represent the system's recommended **production configuration**.

---

# 8. User Customization

Although the system provides a default configuration, users can customize it.

For example:

```text
Supervisor
────────────────────────────

Model
[ GPT-5.6 Luna ▼ ]

Temperature
[ 0.1 ]

Max Completion Tokens
[ 4096 ]

[Save]
```

A user could configure different agents to use different models.

For example:

```text
Supervisor
→ Powerful cloud model

SQL Analyst
→ Lower-cost model

Python Analyst
→ Coding-focused local model

Verifier
→ Powerful cloud model
```

This allows users to optimize the system according to:

* Performance
* Cost
* Hardware
* Privacy
* Model capabilities
* Analysis requirements

---

# 9. Local Mode Web Search

When the system is running in **Local LLM Mode**, the application will provide a Web Search toggle.

Example:

```text
Web Search
────────────────────────────

Allow Web Search        [ OFF ]

Allow the system to search
the internet when required.
```

The user can enable it:

```text
Allow Web Search        [ ON ]
```

This allows the local agent system to access web-search capabilities when required.

The web-search capability is treated as a **tool**, not as an LLM provider.

Conceptually:

```text
                    AI Configuration
                           │
              ┌────────────┴────────────┐
              │                         │
          AI Runtime                 Tools
              │                         │
       ┌──────┴──────┐             Web Search
       │             │
    Local LLM       API
```

Therefore:

```text
LLM: Ollama
Web Search: OFF
```

and:

```text
LLM: Ollama
Web Search: ON
```

are both valid configurations.

---

# 10. Separation Between Agent Architecture and Configuration

The system should maintain a clear separation between:

## Agent Definitions

Controlled by the system developers.

```text
Supervisor
Data Profiler
SQL Analyst
Python Analyst
Statistical Analyst
Visualization Agent
Forecasting Agent
Verification Agent
```

## Orchestration

Controlled by the system.

```text
Which agents are needed?
How many agents are required?
Which agents run?
Which agents run in parallel?
Which agents run sequentially?
When should verification occur?
When should an agent retry?
```

## User Configuration

Controlled by the user.

```text
Provider
Model
Temperature
Max Completion Tokens
Web Search
```

Conceptually:

```text
┌─────────────────────────────────────────────┐
│              AGENT DEFINITIONS              │
│                                             │
│ Agents and responsibilities                 │
│ Controlled by system developers             │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│               ORCHESTRATION                 │
│                                             │
│ Planning and execution                      │
│ Controlled by system                       │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│             USER CONFIGURATION              │
│                                             │
│ Models                                      │
│ Providers                                   │
│ Temperature                                 │
│ Max Completion Tokens                       │
│ Web Search                                  │
└─────────────────────────────────────────────┘
```

---

# 11. Proposed AI Configuration Page Structure

The complete settings page can be organized as:

```text
AI CONFIGURATION
│
├── AI Provider / Runtime
│   │
│   ├── Provider selection
│   ├── Local/API configuration
│   ├── Credentials
│   ├── Connection status
│   ├── Model discovery
│   └── Connection testing
│
├── Agent Configuration
│   │
│   ├── Default Configuration
│   │
│   ├── Supervisor
│   │   ├── Model
│   │   ├── Temperature
│   │   └── Max Completion Tokens
│   │
│   ├── Data Profiler
│   │   ├── Model
│   │   ├── Temperature
│   │   └── Max Completion Tokens
│   │
│   ├── SQL Analyst
│   │   ├── Model
│   │   ├── Temperature
│   │   └── Max Completion Tokens
│   │
│   ├── Python Analyst
│   │   ├── Model
│   │   ├── Temperature
│   │   └── Max Completion Tokens
│   │
│   └── Other predefined agents
│
└── Local Mode Settings
    │
    └── Web Search Toggle
```

---

# 12. Example Complete UI

```text
╔══════════════════════════════════════════════════════╗
║                  AI CONFIGURATION                    ║
╠══════════════════════════════════════════════════════╣
║                                                      ║
║ AI PROVIDER / RUNTIME                                ║
║                                                      ║
║ Provider                                             ║
║ [ Local LLM ▼ ]                                      ║
║                                                      ║
║ Runtime                                              ║
║ [ Ollama ▼ ]                                         ║
║                                                      ║
║ Connection                                           ║
║ ● Auto Detect                                        ║
║ ○ Custom Endpoint                                    ║
║                                                      ║
║ Status: ✓ Connected                                  ║
║                                                      ║
║ Available Models                                     ║
║ [ Qwen 3 14B ]                                       ║
║ [ Qwen 3 Coder ]                                     ║
║ [ Llama ... ]                                        ║
║                                                      ║
║ [Refresh Models]        [Test Connection]            ║
║                                                      ║
╠══════════════════════════════════════════════════════╣
║                                                      ║
║ AGENT CONFIGURATION                                  ║
║                                                      ║
║ Configuration                                        ║
║ [ Production Default ▼ ]                             ║
║                                                      ║
║ ┌──────────────────────────────────────────────────┐ ║
║ │ Supervisor                                       │ ║
║ │ Task planning and orchestration                  │ ║
║ │                                                  │ ║
║ │ Model:                  [ Qwen 3 14B ▼ ]          │ ║
║ │ Temperature:            [ 0.1 ]                  │ ║
║ │ Max Completion Tokens:  [ 4096 ]                 │ ║
║ └──────────────────────────────────────────────────┘ ║
║                                                      ║
║ ┌──────────────────────────────────────────────────┐ ║
║ │ SQL Analyst                                      │ ║
║ │ SQL-based data analysis                          │ ║
║ │                                                  │ ║
║ │ Model:                  [ Qwen 3 14B ▼ ]          │ ║
║ │ Temperature:            [ 0.0 ]                  │ ║
║ │ Max Completion Tokens:  [ 4096 ]                 │ ║
║ └──────────────────────────────────────────────────┘ ║
║                                                      ║
║ ┌──────────────────────────────────────────────────┐ ║
║ │ Python Analyst                                   │ ║
║ │ Python-based data analysis                       │ ║
║ │                                                  │ ║
║ │ Model:                  [ Qwen 3 Coder ▼ ]        │ ║
║ │ Temperature:            [ 0.1 ]                  │ ║
║ │ Max Completion Tokens:  [ 8192 ]                 │ ║
║ └──────────────────────────────────────────────────┘ ║
║                                                      ║
║ ...other predefined agents...                        ║
║                                                      ║
╠══════════════════════════════════════════════════════╣
║                                                      ║
║ LOCAL MODE SETTINGS                                  ║
║                                                      ║
║ Web Search                              [ OFF ]       ║
║                                                      ║
║ Allow agents to access web search when required.     ║
║                                                      ║
╠══════════════════════════════════════════════════════╣
║                                                      ║
║ [ Reset to Defaults ]                    [ Save ]     ║
║                                                      ║
╚══════════════════════════════════════════════════════╝
```

---

# 13. Finalized Requirements

The following requirements are currently considered **finalized**:

* The system is a specialized **multi-agent Data Analyst system**.
* The system supports **local LLMs**.
* The system supports **API-based LLMs**.
* The same analyst system should work across local and cloud deployments.
* AI provider configuration should be presented through a **seamless unified interface**.
* Local LLM setup should be as user-friendly as possible.
* Ollama is a planned local runtime.
* Agents are **predefined by the system**.
* Users do not create arbitrary agents.
* Users can configure predefined agents.
* A **developer-defined default configuration** will be provided.
* The default configuration should allow users to use the system without extensive setup.
* Every agent will have a configurable **model**.
* Every agent will have a configurable **temperature**.
* Every agent will have a configurable **max completion token limit**.
* Users can customize these settings.
* Local mode will provide a **Web Search toggle**.
* Web Search is treated as a tool/capability rather than an LLM provider.
* Agent architecture, orchestration, and user configuration are separate concepts.

---

# 14. Requirements Still To Be Finalized

The following decisions remain open:

### Providers

* Exact cloud providers
* Exact local runtimes
* Custom API support

### Agents

* Exact predefined agent list
* Exact responsibilities
* Which agents can be dynamically instantiated
* Which tools each agent can access

### Defaults

* Default model for each agent
* Default temperature for each agent
* Default max completion tokens for each agent

### Web Search

* Search provider
* Which agents can use web search
* Whether web search should also be available in cloud mode
* Search limits and permissions

### Credentials

* How API keys are stored
* Whether keys are persisted
* Encryption strategy
* User-specific credential isolation

### Configuration Profiles

Potential future functionality:

```text
Production Default
My Local Setup
Cost Optimized
High Accuracy
Custom Configuration
```

Whether multiple configuration profiles will be supported is not yet finalized.

---

# 15. Core Product Principle

The final design principle for the AI Configuration page is:

> **Provide a powerful but simple configuration layer over a predefined, production-controlled multi-agent Data Analyst architecture.**

The user should be able to choose **where the AI runs, which models each agent uses, and how each agent behaves**, without needing to understand or modify the underlying multi-agent architecture.
