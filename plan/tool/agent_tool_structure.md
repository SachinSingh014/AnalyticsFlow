An agent simply outputs a JSON string asking for a tool to be run. Your Python/Node backend intercepts that JSON, actually runs the standard programming function, and then injects the result back into the agent's prompt as a new JSON string.

This is called the **Tool Call Cycle**. Here is the exact structured format for how the agent requests a tool, and how the backend returns the answer.

## The Standard Tool Call Request (Agent ➔ Backend)
When an agent decides it needs to use a tool, it stops writing conversational text and outputs a strict JSON envelope.

**Format:**

```json
{
  "action_type": "tool_call",
  "tool_name": "exact_name_of_tool",
  "parameters": {
    "param_1": "value_1",
    "param_2": "value_2"
  }
}
```

## The Standard Tool Call Response (Backend ➔ Agent)
Once your backend successfully runs the Python code, it passes the result back to the agent so the agent can continue its reasoning loop.

**Format:**

```json
{
  "action_type": "tool_response",
  "tool_name": "exact_name_of_tool",
  "status": "success | error",
  "result": "The raw output string, JSON array, or error stack trace."
}
```

---

## Real-World Examples in Your V1 System
Here is exactly how this looks for the two most critical tools in your workflow.

### Example 1: The Code Executor doing Math
**1. Agent Request:** The Code Executor needs to find the total sales.

```json
{
  "action_type": "tool_call",
  "tool_name": "execute_python",
  "parameters": {
    "python_code": "df.groupby('region')['revenue'].sum().to_dict()"
  }
}
```
*The agent goes to sleep. Your backend runs Pandas.*

**2. Backend Response (Success):** The backend returns the math.

```json
{
  "action_type": "tool_response",
  "tool_name": "execute_python",
  "status": "success",
  "result": "{\"EMEA\": 1500000, \"NA\": 2100000}"
}
```
*The Code Executor wakes up, reads the math, and passes it to the Supervisor via the Agent-to-Agent envelope.*

### Example 2: The Error Correction Loop (Crucial for Reliability)
LLMs write bad code all the time. The tool structure must allow the agent to read its own errors and fix them.

**1. Agent Request:** The Code Executor hallucinates a column name.

```json
{
  "action_type": "tool_call",
  "tool_name": "execute_python",
  "parameters": {
    "python_code": "df['revenues'].sum()"
  }
}
```

**2. Backend Response (Error):** Your backend catches the Pandas KeyError and feeds it directly back to the agent.

```json
{
  "action_type": "tool_response",
  "tool_name": "execute_python",
  "status": "error",
  "result": "KeyError: 'revenues' not found in axis. Available columns are: ['region', 'revenue', 'quarter']."
}
```
*The Code Executor wakes up, reads the error, realizes it added an "s" to revenue, and outputs a new `tool_call` request with the corrected code.*

### Example 3: The Supervisor Updating the Whiteboard
**1. Agent Request:** The Supervisor wants to save the active dataset name so it doesn't forget it.

```json
{
  "action_type": "tool_call",
  "tool_name": "update_analytical_state",
  "parameters": {
    "key": "active_datasets",
    "value": ["sales_data_q3.xlsx"]
  }
}
```

**2. Backend Response:** The backend successfully updates the Redis cache/dictionary.

```json
{
  "action_type": "tool_response",
  "tool_name": "update_analytical_state",
  "status": "success",
  "result": "State updated successfully."
}
```
*(Notice that the tool doesn't return the whole state back to the Supervisor. The Supervisor already knows what it wrote. Returning a simple "success" saves tokens).*

---

## How This Interacts with the Middleware Trace
Because you are using the Event Middleware (Trace and Span), your backend automatically logs both of these JSON blocks.

- It logs the Agent's Request payload as the `input_payload`.
- It logs the Backend's Response payload as the `output_payload`.

This guarantees that if the Code Executor gets stuck in a loop writing bad Python, you can look at the database trace and see the exact Ping-Pong match between the Agent and the Tool.