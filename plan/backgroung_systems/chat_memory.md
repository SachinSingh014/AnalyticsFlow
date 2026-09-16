Layer 2 (The Rolling Session Summary) often feels tricky because it has to balance two opposing needs: it must compress long conversations so you don't exhaust your context window, but it must never make the user wait for an extra LLM call to finish.

Here is the step-by-step breakdown of exactly when it runs, how the data moves, and why it guarantees your system never forgets context or suffers from lag.

1. When Does Layer 2 Actually Run?
Layer 2 runs asynchronously in the background immediately after the assistant finishes responding to the user.

It never runs while the user is waiting for an answer.

If you ran summarization before generating the answer, every user turn would suffer from double latency (1 LLM call to summarize + 1 LLM call to answer = 6 to 10 seconds of waiting). Instead, the request lifecycle looks like this:

User sends message (Turn 4).

Backend stitches together the current state + existing summary + sliding window buffer.

System agents run, compute, and stream the final answer back to the user.

The user's screen is done and idle.

Only now does Layer 2 trigger in the background.

2. The Mechanics: How It Operates Step-by-Step
Imagine your Layer 1 sliding window is set to hold 4 messages (2 full user-assistant turns).

Session History:
Turn 1: User says "Here is my sales.xlsx. Filter for European regions."
Turn 1: Assistant replies "Filtered. Found 1,200 rows in EMEA."
Turn 2: User says "What's the total revenue?"
Turn 2: Assistant replies "Total revenue for EMEA is €4.2M."
Turn 3: User says "Now compare that with APAC."
Turn 3: Assistant replies "APAC revenue is €3.1M."
At Turn 3, your history has 6 messages, but your sliding window can only hold 4.

Step 1: The Eviction
The backend identifies that Turn 1 (User: Filter for EMEA, Assistant: Found 1,200 rows) must be evicted from the active sliding window to keep the prompt slim.
Instead of deleting Turn 1, the backend bundles Turn 1 into a background payload.

Step 2: The Fire-and-Forget Dispatch
Your backend web server (e.g., FastAPI, Node, or Celery) dispatches an asynchronous task:

Python
background_tasks.add_task(update_rolling_summary, session_id, evicted_messages)
The HTTP connection to the user closes. The user is reading their answer, completely unaware that a background process just started.

Step 3: The Delta Summarization Call
The background worker loads the previous summary from the database (if this is Turn 1, previous summary is empty).
It calls a fast, cheap model with a strictly bounded prompt:

System Prompt:

"You are an analytical session compressor. Update the Existing Summary using the Newly Evicted Messages.

Retain all hard metrics, dataset names, column filters, and core user goals.

Drop conversational pleasantries.

Limit output strictly to 3–4 concise bullet points."

Input:

Existing Summary: None

Newly Evicted Messages:

User: "Here is my sales.xlsx. Filter for European regions."

Assistant: "Filtered. Found 1,200 rows in EMEA."

Step 4: The Database Overwrite
The cheap model outputs:

Plaintext
- Dataset: sales.xlsx
- Active filter: EMEA region (1,200 records)
- Baseline metric: Initial inspection complete
The background task updates the session_summaries table in your database with this text.

3. What Happens on Turn 4?
When the user sends their next message:

User: "Can you chart both of them side by side?"

Your prompt builder constructs the context for the Supervisor like this:

Markdown
[SESSION SUMMARY - Long-Term Context]
- Dataset: sales.xlsx
- Active filter: EMEA region (1,200 records)
- Baseline metric: Initial inspection complete

[RECENT CONVERSATION - Verbatim Buffer]
User: "What's the total revenue?"
Assistant: "Total revenue for EMEA is €4.2M."
User: "Now compare that with APAC."
Assistant: "APAC revenue is €3.1M."

[CURRENT REQUEST]
User: "Can you chart both of them side by side?"
The Supervisor has the exact metrics for EMEA and APAC in the recent buffer, understands the initial dataset constraints from the summary, and never saw Turn 1's raw conversational text.

4. The Edge Case: What if the User Types Fast?
A common fear is: What if the user replies before the background summarization finishes?

Because your Layer 1 sliding window maintains an overlap (e.g., 4 to 6 messages), there is zero risk of amnesia:

Even if the background task takes 2 seconds to update the summary, the immediate context the user is replying to is still sitting right inside the Layer 1 verbatim buffer.

The system reads the previous version of the summary until the new one finishes writing.

Once the background task finishes writing to the database, the very next turn will seamlessly pick up the updated summary.

5. Minimal Backend Implementation (FastAPI / Python)
Python
from fastapi import FastAPI, BackgroundTasks
import asyncio

app = FastAPI()

async def summarize_in_background(session_id: str, evicted_messages: list):
    # 1. Fetch current summary from DB/Redis
    old_summary = await db.get_session_summary(session_id)
    
    # 2. Fast, cheap LLM call
    new_summary = await cheap_llm.generate(
        prompt=f"Existing: {old_summary}\nNew content: {evicted_messages}"
    )
    
    # 3. Save back to DB
    await db.save_session_summary(session_id, new_summary)

@app.post("/chat")
async def handle_chat(user_msg: str, session_id: str, bg: BackgroundTasks):
    # Fetch existing state & run the agent workflow
    summary = await db.get_session_summary(session_id)
    recent_buffer = await db.get_sliding_window(session_id)
    
    response = await run_supervisor(user_msg, summary, recent_buffer)
    
    # Check if sliding window overflowed
    evicted_turns = recent_buffer.append_and_evict(user_msg, response)
    
    if evicted_turns:
        # Fire and forget: does not block the return statement
        bg.add_task(summarize_in_background, session_id, evicted_turns)
        
    return {"response": response}
This decoupled design keeps your active agent chain running at peak speed while quietly preventing long-term conversational memory from collapsing.