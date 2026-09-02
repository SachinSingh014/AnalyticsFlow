# MCP Integration — Finalized Requirements

## 1. Overview

The Data Analyst multi-agent system will support **Model Context Protocol (MCP)** as a standardized mechanism for integrating and calling external tools.

MCP will be used primarily for:

* Tool discovery
* Tool invocation
* External tool integration
* Communication with MCP-compatible services

MCP will **not** be responsible for:

* Agent orchestration
* Agent creation
* Agent memory
* Analytical Knowledge management
* Analytical State management
* Conversation management
* Core Python/SQL execution architecture
* Verification logic
* Security/policy architecture

The core system architecture remains controlled by the Data Analyst platform.

---

# 2. Core Design Principle

The fundamental architectural decision is:

> **MCP is the standardized external tool/integration protocol of the platform, not the foundation of the multi-agent architecture.**

Conceptually:

```text
MCP
│
└── External Tool / Integration Protocol
    │
    ├── Tool Discovery
    ├── Tool Invocation
    └── Tool Interaction
```

The platform itself remains responsible for the intelligence and orchestration:

```text
Data Analyst Platform
│
├── Agent Orchestration
├── Supervisor
├── Memory System
├── Analytical Knowledge System
├── Analytical State
├── RAG
├── Python Execution
├── SQL Execution
├── Verification
├── Security / Policies
└── MCP Integration
```

---

# 3. Why MCP Is Being Added

A production-grade Data Analyst system will eventually need to interact with many external systems.

Potential examples include:

```text
Databases
File systems
Cloud storage
Google Drive
GitHub
Business applications
External APIs
Data platforms
Other enterprise services
```

Without a standardized integration protocol, the platform could require a separate custom integration for every service.

For example:

```text
PostgreSQL Integration
MySQL Integration
Snowflake Integration
Google Drive Integration
GitHub Integration
Salesforce Integration
...
```

MCP provides a standardized protocol through which compatible external services can expose tools to the application.

Conceptually:

```text
                  Data Analyst Platform
                           │
                       MCP Client
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
      MCP Server       MCP Server       MCP Server
          │                │                │
          ▼                ▼                ▼
       Database          Files          External API
```

---

# 4. MCP's Role in the System

MCP will primarily provide the **tool integration layer**.

An agent may need to perform an external operation.

For example:

```text
Agent:
"Query the connected customer database."
```

The request can travel through the tool layer:

```text
Agent
  │
  ▼
Agent Tool Layer
  │
  ▼
MCP Client
  │
  ▼
MCP Server
  │
  ▼
Database
```

The returned result then travels back:

```text
Database
  │
  ▼
MCP Server
  │
  ▼
MCP Client
  │
  ▼
Agent Tool Layer
  │
  ▼
Agent
```

---

# 5. Native Tools vs MCP Tools

The system will support two categories of tools.

## 5.1 Native Tools

Native tools are tools that are directly controlled and implemented by the Data Analyst platform.

Examples may include:

```text
Python Execution
SQL Execution
Visualization
Analytical Knowledge
Internal Data Operations
Verification
Other platform-specific tools
```

Conceptually:

```text
Agent
  │
  ▼
Agent Tool Layer
  │
  ▼
Native Tool
  │
  ▼
Platform Infrastructure
```

---

## 5.2 MCP Tools

MCP tools are tools exposed through MCP-compatible servers.

Examples may include:

```text
Database tools
File-system tools
Cloud-storage tools
Google Drive tools
GitHub tools
External API tools
Enterprise application tools
```

Conceptually:

```text
Agent
  │
  ▼
Agent Tool Layer
  │
  ▼
MCP Client
  │
  ▼
MCP Server
  │
  ▼
External System
```

---

# 6. Unified Tool Layer

Agents should ideally interact with a **unified tool layer**.

The agent should not need to fundamentally care whether a capability is implemented as a native tool or exposed through MCP.

```text
                         AGENT
                           │
                           ▼
                    AGENT TOOL LAYER
                           │
              ┌────────────┴────────────┐
              │                         │
              ▼                         ▼
        Native Tools                MCP Tools
              │                         │
       ┌──────┼──────┐                  ▼
       │      │      │              MCP Client
       ▼      ▼      ▼                  │
     Python  SQL   Knowledge            ▼
                                    MCP Servers
```

This creates a consistent tool interface for agents.

---

# 7. MCP Client

The platform will contain an MCP client layer responsible for communicating with MCP servers.

Conceptually:

```text
Agent
  │
  ▼
Tool Layer
  │
  ▼
MCP Client
  │
  ▼
MCP Server
```

The MCP client is responsible for MCP-specific communication and interaction.

The agents themselves should not need to implement MCP protocol details.

---

# 8. MCP Servers

External services can be exposed to the platform through MCP servers.

For example:

```text
MCP Server
    │
    ├── Database tools
    ├── File tools
    ├── Search tools
    └── Other service tools
```

A server can expose capabilities that the platform can discover and invoke.

The exact MCP servers supported by the system will be determined later.

---

# 9. Tool Discovery

A major benefit of MCP is standardized capability discovery.

Conceptually:

```text
MCP Server
    │
    ▼
Available Tools
    │
    ├── query_database
    ├── get_schema
    ├── list_files
    └── read_file
```

The platform can discover the capabilities exposed by a connected MCP server.

Those capabilities can then be made available through the platform's tool layer.

---

# 10. Tool Invocation

Once a tool is available, an agent can request its execution.

Example:

```text
Agent
  │
  ▼
Tool Request
  │
  ▼
MCP Client
  │
  ▼
MCP Server
  │
  ▼
External Tool
  │
  ▼
Result
```

The result is then returned to the agent for further reasoning.

---

# 11. MCP and Agent Orchestration

MCP will **not** control agent orchestration.

The Supervisor remains responsible for deciding:

```text
Which agents are required?
How many agents are required?
Which tasks should be created?
Which tasks can run in parallel?
Which tasks must run sequentially?
When should agents retry?
When should verification occur?
When should the analysis finish?
```

Conceptually:

```text
                    Supervisor
                         │
                         ▼
                 Task / Agent Plan
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
       Agent A        Agent B        Agent C
          │              │              │
          ▼              ▼              ▼
       Tool Layer     Tool Layer     Tool Layer
          │              │              │
       Native/MCP     Native/MCP     Native/MCP
```

MCP only handles the tool/integration side.

---

# 12. MCP and Memory

MCP will not manage the platform's memory system.

The Data Analyst system will maintain its own memory architecture:

```text
Memory System
│
├── Global Memory
├── Chat Memory
└── Recent Conversation Context
```

MCP does not replace these components.

The system's memory remains under the control of the platform.

---

# 13. MCP and Analytical Knowledge

The Analytical Knowledge System also remains a native subsystem.

It contains:

```text
Analytical Knowledge System
│
├── Analytical Knowledge Tool
├── Knowledge Manager
├── Analytical State
└── RAG
```

Agents interact with it through the platform's own Analytical Knowledge Tool.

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

MCP does not replace the Analytical Knowledge Tool.

---

# 14. MCP and Python Execution

Python execution will remain a core platform capability.

The system can maintain its own controlled Python execution architecture:

```text
Python Analyst
      │
      ▼
Python Tool
      │
      ▼
Execution Security
      │
      ▼
Sandbox
      │
      ▼
Python
```

This is separate from MCP.

An external MCP server could potentially provide other Python-related capabilities, but the platform's core analytical execution environment remains under its own control.

---

# 15. MCP and SQL Execution

Similarly, SQL execution should remain a controlled native capability where appropriate.

Conceptually:

```text
SQL Analyst
    │
    ▼
SQL Tool
    │
    ▼
SQL Validation
    │
    ▼
Permission / Policy Check
    │
    ▼
Query Executor
    │
    ▼
Database
```

MCP can also be used to connect to external database capabilities when appropriate.

However, the platform should not assume that every database interaction must be MCP-based.

---

# 16. Why Core Tools Should Remain Native

Some capabilities are fundamental to the product itself.

Examples:

```text
Analytical Knowledge
Python execution
SQL execution
Verification
Agent state
Security policies
```

Keeping these capabilities under the platform's control provides:

* More predictable behavior
* Better security
* Easier auditing
* Better performance control
* Consistent interfaces
* Stronger validation
* Easier testing
* Better product-specific functionality

MCP should primarily extend the platform rather than replace its internal architecture.

---

# 17. MCP Security Boundary

MCP tools should not automatically receive unrestricted access.

A production system should place a security/policy layer around tool invocation.

Conceptually:

```text
Agent
  │
  ▼
Tool Request
  │
  ▼
Permission / Policy Engine
  │
  ├── Authentication
  ├── Authorization
  ├── Tool permissions
  ├── Resource permissions
  ├── Rate limits
  ├── Timeouts
  └── Security validation
  │
  ▼
MCP Client
  │
  ▼
MCP Server
```

This is particularly important for a Data Analyst system because tools may provide access to sensitive business data.

---

# 18. MCP Server Trust

The platform should not blindly trust arbitrary MCP servers.

Potential future requirements include:

```text
Server identity
Server authentication
Server authorization
Trusted server configuration
Allowed tools
Allowed resources
Network restrictions
Credential management
Audit logging
```

An MCP server should be treated as an integration endpoint with an appropriate trust boundary.

---

# 19. Tool Permissions

The system should eventually support agent-level tool permissions.

For example:

| Agent               | Native Tools  | MCP Tools    |
| ------------------- | ------------- | ------------ |
| Supervisor          | Approved      | Approved     |
| Data Profiler       | Data tools    | Approved     |
| SQL Analyst         | SQL           | Database MCP |
| Python Analyst      | Python        | Approved     |
| Visualization Agent | Visualization | Limited      |
| Verification Agent  | Verification  | Approved     |

The exact permission matrix will be finalized later.

The key principle is:

> **An agent should only have access to the tools it needs.**

---

# 20. MCP Configuration

MCP configuration should eventually be exposed through the application's settings/integration interface.

Potential structure:

```text
Settings
│
├── AI Configuration
│
├── Memory
│
├── Analytical Knowledge
│
└── Integrations
      │
      └── MCP
           │
           ├── Connected Servers
           ├── Add Server
           ├── Configure Server
           ├── Available Tools
           ├── Permissions
           └── Enable / Disable
```

Example:

```text
MCP Servers

┌──────────────────────────────────┐
│ PostgreSQL                       │
│                                  │
│ Status: ● Connected              │
│ Tools: 5                         │
│                                  │
│ [Configure] [Disable]            │
└──────────────────────────────────┘

┌──────────────────────────────────┐
│ Google Drive                     │
│                                  │
│ Status: ● Connected              │
│ Tools: 4                         │
│                                  │
│ [Configure] [Disable]            │
└──────────────────────────────────┘
```

The exact UI will be designed later.

---

# 21. Local Deployment

MCP should work with the local version of the Data Analyst platform.

Conceptually:

```text
                    LOCAL DATA ANALYST
                           │
                    Agent System
                           │
                      Tool Layer
                           │
              ┌────────────┴────────────┐
              │                         │
        Native Tools               MCP Client
              │                         │
              │                  ┌──────┴──────┐
              │                  │             │
              ▼                  ▼             ▼
       Local Python         Local MCP      External MCP
       Local SQL            Server         Server
```

This allows users to integrate local or external services while keeping the core analytical system local.

---

# 22. Cloud Deployment

MCP should also work in the deployed web version.

Conceptually:

```text
                         USER
                           │
                           ▼
                         WEB UI
                           │
                           ▼
                     CLOUD BACKEND
                           │
                       Supervisor
                           │
                       Tool Layer
                           │
                  ┌────────┴────────┐
                  │                 │
            Native Tools        MCP Client
                  │                 │
                  │           MCP Servers
                  │                 │
                  ▼                 ▼
             Platform          External
             Services          Services
```

The same high-level agent architecture can therefore work in both deployment modes.

---

# 23. MCP and User API Keys

MCP integrations may require credentials.

These credentials should be handled by the platform's security and credential-management architecture.

The agent should not directly receive raw credentials whenever possible.

Instead:

```text
Agent
  │
  ▼
Tool Request
  │
  ▼
Permission Layer
  │
  ▼
Credential Manager
  │
  ▼
MCP Client
  │
  ▼
MCP Server
```

Credentials should not be unnecessarily exposed to agent prompts or model context.

---

# 24. MCP and Observability

Every MCP tool invocation should eventually be observable.

The platform should be able to record information such as:

```text
Request ID
User / Tenant
Agent
Tool
MCP Server
Timestamp
Execution duration
Success / Failure
Error
Resource accessed
Cost, where applicable
```

For example:

```text
Request:
req_123

Agent:
SQL Analyst

MCP Server:
Database Server

Tool:
query_database

Status:
Success

Execution Time:
1.8 seconds
```

This makes external tool usage auditable.

---

# 25. MCP Failures

MCP servers may become unavailable or return errors.

The system should treat MCP failures as normal operational failures rather than allowing the entire agent system to fail unexpectedly.

Conceptually:

```text
Agent
  │
  ▼
MCP Tool
  │
  ▼
MCP Server
  │
  └── ERROR
       │
       ▼
Tool Error Handler
       │
       ├── Retry
       ├── Alternative tool
       ├── Alternative agent
       └── Inform Supervisor
```

The exact retry and fallback strategy will be finalized later.

---

# 26. MCP Does Not Mean Every Tool Must Be External

The system can have a mixture of:

```text
Native Tool
MCP Tool
```

For example:

```text
Supervisor
    │
    ├── Analytical Knowledge Tool → Native
    ├── Python Tool              → Native
    ├── SQL Tool                 → Native
    ├── Visualization Tool      → Native
    ├── Web Search Tool         → Native/Platform-controlled
    └── Customer DB             → MCP
```

This hybrid approach is intentional.

---

# 27. Example End-to-End MCP Workflow

Suppose the user asks:

> "Analyze the sales data from our connected PostgreSQL database."

### Step 1 — Supervisor

Determines that database access is required.

```text
Supervisor
    ↓
Database Analysis Task
```

### Step 2 — Tool Selection

The SQL Analyst determines that the required database capability is available through MCP.

```text
SQL Analyst
    ↓
Database Tool
    ↓
MCP
```

### Step 3 — Policy Check

The platform validates:

```text
Can this agent access the database?
Can this agent access this schema?
Can this agent execute this operation?
```

### Step 4 — MCP Invocation

```text
MCP Client
    ↓
MCP Server
    ↓
PostgreSQL
```

### Step 5 — Result

The database result returns through MCP.

```text
PostgreSQL
    ↓
MCP Server
    ↓
MCP Client
    ↓
SQL Analyst
```

### Step 6 — Analysis

The SQL Analyst interprets the data and may use other native tools.

```text
SQL Analyst
    │
    ├── MCP Database Tool
    │
    ├── Analytical Knowledge Tool
    │
    └── Python Tool
```

### Step 7 — Result Storage

Important findings can be submitted to the Analytical Knowledge System.

```text
SQL Analyst
    ↓
Analytical Knowledge Tool
    ↓
Knowledge Manager
    ↓
Analytical State
```

---

# 28. Final Architecture

The current architecture becomes:

```text
                         DATA ANALYST SYSTEM
                                  │
                           ┌──────┴──────┐
                           │ Supervisor  │
                           └──────┬──────┘
                                  │
                           Agent Workforce
                                  │
                           ┌──────┴──────┐
                           │ Tool Layer  │
                           └──────┬──────┘
                                  │
                ┌─────────────────┼─────────────────┐
                │                 │                 │
                ▼                 ▼                 ▼
          Native Tools     Analytical          MCP Client
                           Knowledge Tool           │
                │                 │                 │
        ┌───────┼──────┐          │          ┌──────┴──────┐
        │       │      │          │          │             │
        ▼       ▼      ▼          ▼          ▼             ▼
     Python    SQL   Charts    State + RAG  MCP Server   MCP Server
                                             │             │
                                             ▼             ▼
                                          Database       External
                                                         Service
```

---

# 29. Relationship With Other System Components

The overall platform now has the following major components:

```text
Data Analyst Platform
│
├── User Interface
│
├── Authentication
│
├── AI Configuration
│
├── Supervisor / Orchestrator
│
├── Predefined Agent Workforce
│
├── Memory System
│   ├── Global Memory
│   ├── Chat Memory
│   └── Recent Conversation Context
│
├── Analytical Knowledge System
│   ├── Analytical State
│   ├── RAG
│   ├── Knowledge Manager
│   └── Analytical Knowledge Tool
│
├── Native Tool Layer
│   ├── Python
│   ├── SQL
│   ├── Visualization
│   └── Other internal tools
│
├── MCP Integration
│   ├── MCP Client
│   ├── MCP Server Management
│   └── MCP Tool Gateway
│
├── Verification
│
├── Security / Policy Engine
│
├── Observability
│
└── Evaluation
```

---

# 30. What MCP Is Responsible For

MCP is responsible for:

* Standardized external tool integration
* Tool discovery
* Tool invocation
* MCP server communication
* External capability integration
* Providing a consistent protocol for MCP-compatible services

---

# 31. What MCP Is NOT Responsible For

MCP will not be responsible for:

* Agent orchestration
* Supervisor logic
* Dynamic agent allocation
* Agent memory
* Global memory
* Chat memory
* Recent conversation context
* Analytical State management
* RAG management
* Knowledge Manager logic
* Core Python execution
* Core SQL execution
* Verification logic
* User authentication
* Tenant isolation
* Core security policies
* Cost management
* Agent lifecycle management

These remain responsibilities of the Data Analyst platform.

---

# 32. Finalized MCP Requirements

The following decisions are currently finalized:

* The system will support MCP.
* MCP will primarily be used for **tool calling and external integrations**.
* MCP will be treated as an integration protocol.
* The system will have an MCP client layer.
* Agents will interact with tools through a unified tool layer.
* Tools can be either native or MCP-backed.
* Agents should not need to understand MCP implementation details.
* MCP will not replace the Supervisor.
* MCP will not replace the agent orchestration system.
* MCP will not replace the Memory System.
* MCP will not replace the Analytical Knowledge System.
* MCP will not replace native Python execution.
* MCP will not replace native SQL execution.
* Core platform-specific capabilities will remain under the platform's control.
* External services can be integrated through MCP.
* MCP tools will be subject to platform-level permissions and security controls.
* MCP credentials should be handled through secure credential-management mechanisms.
* MCP tool usage should be observable and auditable.
* MCP failures should be handled through normal tool-error and fallback mechanisms.
* MCP should support both local and cloud deployments.

---

# 33. Core Architectural Principle

> **MCP extends the Data Analyst platform; it does not define the Data Analyst platform.**

The platform owns:

```text
Intelligence
Orchestration
Memory
Analytical Knowledge
Execution
Verification
Security
```

MCP provides:

```text
Standardized external tool connectivity
```

Therefore, the final conceptual relationship is:

```text
                     DATA ANALYST PLATFORM
                              │
                    ┌─────────┴─────────┐
                    │    Agent System   │
                    └─────────┬─────────┘
                              │
                        Unified Tool Layer
                              │
                 ┌────────────┴────────────┐
                 │                         │
            Native Tools              MCP Tools
                 │                         │
        Platform-controlled         External integrations
                 │                         │
                 ▼                         ▼
           Core capabilities         MCP Servers
```

This approach gives the system the flexibility of MCP while preserving full control over the core architecture of the production-grade Data Analyst platform.
