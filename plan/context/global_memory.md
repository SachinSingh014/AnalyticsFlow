To make Global Memory fast and reliable for your agents, it should not be stored as a massive block of unstructured text. If you just append sentences to a text file every time the user states a preference, the context window will bloat, and the agents will eventually receive conflicting rules (e.g., "Use line charts" from March, and "Never use line charts" from September).

You need a structured database schema—typically a NoSQL Document (like MongoDB) or a flat SQL table—built around Key-Value pairs with Categories. This allows your backend to quickly pull only the relevant rules and overwrite outdated facts.

Here is the production-grade structure for your Layer 3 Global Memory.

The Database Schema
If you are using a relational database (like PostgreSQL or SQLite for V1), your global_memory table needs these exact columns:

user_id (String): The unique identifier for the user.

category (String/Enum): Groups the memory so you don't inject formatting rules into the Data Strategist, or domain knowledge into the Response Formatter.

Categories: demographic, formatting_preference, analytical_constraint, domain_knowledge.

memory_key (String): A unique identifier for the specific fact. This is crucial because it allows the system to overwrite old data instead of stacking it. (e.g., preferred_coding_framework).

memory_value (String/JSON): The actual fact or rule.

last_updated (Timestamp): Tracks when the Memory Manager last modified this record.

Example: A Populated Global Memory Profile
Here is what the database records look like in practice when populated with a user's persistent context:

JSON
[
  {
    "user_id": "user_7749",
    "category": "demographic",
    "memory_key": "user_name",
    "memory_value": "Sachin Singh",
    "last_updated": "2026-09-15T10:00:00Z"
  },
  {
    "user_id": "user_7749",
    "category": "domain_knowledge",
    "memory_key": "technical_stack",
    "memory_value": "Specializes in AI/ML, PyTorch, TensorFlow, and Python. Actively builds custom SLMs and multimodal virtual assistants.",
    "last_updated": "2026-09-16T14:20:00Z"
  },
  {
    "user_id": "user_7749",
    "category": "formatting_preference",
    "memory_key": "chart_style",
    "memory_value": "Prefers high-contrast bar charts. Dislikes pie charts.",
    "last_updated": "2026-09-12T09:15:00Z"
  },
  {
    "user_id": "user_7749",
    "category": "analytical_constraint",
    "memory_key": "code_execution_rules",
    "memory_value": "Always favor pure Pandas for data manipulation before falling back to DuckDB.",
    "last_updated": "2026-08-20T11:45:00Z"
  }
]
How the Agents Interact with this Structure
1. Writing to Memory (The Memory Manager):
When the asynchronous Memory Manager Agent reads a finished trace and notices a new rule, it outputs a tool call to update_global_memory.
Because your schema uses a memory_key, if the user suddenly says "Actually, I want to use DuckDB for everything now," the Memory Manager issues a tool call with the key code_execution_rules. The backend finds that exact key and overwrites the value. The memory never bloats.

2. Reading from Memory (The Python Backend):
Agents do not call a tool to read this database. When a new chat turn starts, your Python backend does a rapid query to grab the user's active profile and injects it into the system prompt.

Crucially, you can filter by category to enforce the Principle of Least Privilege:

The Data Strategist Agent only gets the domain_knowledge and demographic categories to help it brainstorm relevant AI/ML hackathon or project ideas.

The Response Formatter Agent only gets the formatting_preference and demographic categories so it knows to address the user correctly and output the right chart types.

The Code Executor Agent gets nothing from this database, keeping its context perfectly clean for math.


the knowledge graph global memory will be applied in v3 of this system.
