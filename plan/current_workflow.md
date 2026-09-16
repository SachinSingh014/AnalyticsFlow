Here is the complete, end-to-end lifecycle of a single user request in your architecture. This traces everything from the moment the user clicks "Send" to the moment the chart appears on their screen—including the invisible middleware logs, context assembly, and background memory updates that happen milliseconds behind the scenes.

### 1. Initialization & Context Assembly: Application Backend (Zero LLM Tokens)
The user sends their first message: *"I need you to look at my Q3 sales Excel file, calculate total revenue by region, and show me a chart."*

- **Trace Creation:** The Event Middleware intercepts the HTTP request and generates a unique ID (Trace: `req_001`). Every action from this point forward will attach a "Span" to this ID.
- **Context Stitching:** Your Python backend fetches the three memory layers:
  - **Global Memory:** `{"role": "VP of Sales", "tone": "professional"}`
  - **Session Summary:** `null` (since this is a new chat).
  - **Sliding Window:** `null` (no previous messages).
- The backend packages this context and passes it to the front door.

### 2. Intent Parsing: Interaction Agent (Agent 1)
- **SPAN START:** `InteractionAgent.parse_intent`
- **Action:** The Interaction Agent receives the user's prompt. It is strictly prompted to classify the intent. It ignores database schemas and math; it only asks, "Is this a valid data analysis request?"
- **Output:** It extracts the core goal: *"Calculate total Q3 revenue by region and generate a chart."* It passes this clean goal to the orchestrator.
- **SPAN END:** `InteractionAgent` (Result: Goal Extracted)

### 3. Planning & State Lock: Supervisor Agent (Agent 2)
- **SPAN START:** `Supervisor.orchestrate`
- **Action:** The Supervisor receives the goal, the Dataset Metadata (the Excel columns), and the Global Memory. It realizes it needs to delegate the math.
- **Tool Call:** It calls `update_analytical_state(key="current_goal", value="Q3 revenue by region")`.
- **Backend Intercept:** The Python backend updates the strictly-typed JSON Whiteboard in memory.
- **Routing:** The Supervisor commands the Code Executor: *"Write Python to group by region and sum the revenue column."*

### 4. Computation: Code Executor (Agent 10)
- **SPAN START:** `CodeExecutor.execute_python`
- **Context Pruning:** Before the prompt hits the Code Executor, your backend physically strips out the user's chat history and Global Memory. The agent only sees the Whiteboard JSON and the Dataset Metadata.
- **Tool Call:** The agent outputs a tool JSON: `execute_python(code="df.groupby('region')['revenue'].sum()")`.
- **Backend Execution:** The backend runs the Pandas code in a secure sandbox against the Excel file.
- **Result:** The sandbox returns a tiny JSON array: `[{"region": "NA", "rev": "500k"}, {"region": "EMEA", "rev": "300k"}]`.
- **SPAN END:** `CodeExecutor` (Result: Math completed)

### 5. Visualization & Handoff: Supervisor Agent (Agent 2)
- **State Update:** The Supervisor wakes back up, reads the math, and calls `update_analytical_state(key="established_facts", value="NA: 500k, EMEA: 300k")`.
- **Tool Call:** Knowing the user asked for a chart, the Supervisor calls `generate_chart(type="bar", data=[...])`.
- **Backend Execution:** Your Python charting library renders a PNG, saves it, and returns the filepath `/charts/q3_rev.png` to the Supervisor.
- **Drafting:** The Supervisor compiles all the facts and the chart path into a `Draft_Payload`.
- **SPAN END:** `Supervisor.orchestrate`

### 6. Quality Control (The Circuit Breaker): Validation Agent (Agent 8)
- **SPAN START:** `ValidationAgent.evaluate_draft`
- **Action:** The backend pauses the workflow and sends the `Draft_Payload` and the `User_Original_Prompt` to the Validation Agent.
- **The Check:** The judge looks to see if the draft answers the prompt. Did it calculate revenue? Yes. Is it by region? Yes. Is there a chart? Yes.
- **Result:** It returns a structured JSON: `{"pass": true, "score": 100}`. (If it failed, the backend would bounce it back to the Supervisor to try again, capped at 2 retries).
- **SPAN END:** `ValidationAgent`

### 7. Presentation: Response Formatter (Agent 9)
- **SPAN START:** `ResponseFormatter.render`
- **Action:** This agent is handed the validated facts, the chart path, and the Global Memory.
- **Drafting:** It notices the Global Memory says the user is a "VP of Sales" who likes a "professional tone." It writes the final Markdown UI response, embedding the chart perfectly.
- **Delivery:** The HTTP connection resolves, and the polished text and chart appear on the user's screen.
- **SPAN END:** `ResponseFormatter`

### 8. Asynchronous Cleanup: Memory Layers 1, 2, and 3
The user is now looking at their screen. The frontend is idle. Behind the scenes, the backend triggers the cleanup queue:

- **Sliding Window (Layer 1):** The backend appends the user's prompt and the Formatter's final answer to the deque buffer.
- **Rolling Summary (Layer 2):** Because the sliding window is not yet full (this was only Turn 1), no messages are evicted, so the async summarizer stays asleep.
- **Global Memory Extraction (Layer 3):** The `Trace_ID` log is shipped to the Memory Manager Agent. It scans the interaction in the background. Finding no permanent preference declared by the user (like "I prefer line charts"), it goes back to sleep.

---
This modular pipeline guarantees that the system never bloats the context window, logs every action flawlessly without relying on the LLM to remember to do it, and keeps latency low by separating the reasoning engine (Supervisor) from the math engine (Code Executor).