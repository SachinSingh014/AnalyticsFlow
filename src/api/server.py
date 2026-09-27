import os
import sys
import uuid
import json
from contextlib import asynccontextmanager
from pydantic import BaseModel
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.memory.chat_history_db import get_session_messages, get_user_sessions, save_message
from src.memory.checkpointer import load_whiteboard
from src.memory.sliding_window import push_message
from src.schemas.state_models import AgentState, WhiteboardState
from src.core.middleware import start_trace, set_root_span, set_session_id
from src.core.connections import seed_dataset_registry
import uvicorn

# We must import build_graph from main
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from main import build_graph

graph_app = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global graph_app
    print("Compiling LangGraph Workflow...")
    seed_dataset_registry()
    graph_app = build_graph()
    yield
    print("Shutting down AnalyticsFlow API...")

app = FastAPI(title="AnalyticsFlow API", lifespan=lifespan)

# Setup CORS to allow the React frontend to communicate with this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve charts statically
chart_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scratch", "charts")
os.makedirs(chart_dir, exist_ok=True)
app.mount("/charts", StaticFiles(directory=chart_dir), name="charts")

class ChatRequest(BaseModel):
    user_id: str
    message: str
    session_id: Optional[str] = None  # If None, a new session is created

from fastapi.responses import StreamingResponse

@app.post("/api/chat")
def chat_endpoint(req: ChatRequest):
    """
    Primary chat endpoint. Sends a user message into the LangGraph state machine,
    saves the history, and streams the status and AI's response via SSE.
    """
    global graph_app
    if not graph_app:
        raise HTTPException(status_code=500, detail="Graph not initialized")
        
    session_id = req.session_id
    if not session_id:
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        
    def event_stream():
        # 1. Initialize Tracing & Middleware Context
        set_session_id(session_id)
        trace_id = start_trace()
        set_root_span(f"span_root_{trace_id[-8:]}")
        
        # 2. Reload Whiteboard
        existing_whiteboard = load_whiteboard(session_id)
        whiteboard = existing_whiteboard or WhiteboardState()
        
        # 3. Build Graph State
        turn_state: AgentState = {
            "session_id": session_id,
            "user_id": req.user_id,
            "user_original_prompt": req.message,
            "action_type": None,
            "payload": None,
            "whiteboard": whiteboard,
            "final_response": None,
        }
        
        try:
            # 4. Invoke LangGraph with stream
            final_state = None
            status_map = {
                "interaction": "Understanding request...",
                "context_hydrator": "Hydrating context...",
                "supervisor": "Supervisor orchestrating...",
                "code_executor": "Code Executor analyzing data...",
                "data_strategist": "Analyzing strategy...",
                "chart_tool": "Generating visualization...",
                "report_agent": "Drafting report...",
                "semantic_retriever": "Searching documents...",
                "memory_manager": "Updating long-term memory...",
                "validator": "Validating results...",
                "formatter": "Formatting response..."
            }
            
            for output in graph_app.stream(turn_state, config={"recursion_limit": 20}):
                # output is a dict with node name as key
                for node_name, state_update in output.items():
                    if node_name in status_map:
                        status_str = status_map[node_name]
                        yield f"event: status\ndata: {status_str}\n\n"
                    
                    if "whiteboard" in state_update and state_update["whiteboard"]:
                        wb = state_update["whiteboard"]
                        context_data = json.dumps({
                            "current_goal": wb.current_goal,
                            "active_datasets": wb.active_datasets,
                            "status": wb.status
                        })
                        yield f"event: context_update\ndata: {context_data}\n\n"

                    # Keep track of the latest state to get final_response
                    final_state = state_update
            
            # Use the state from the final node
            if final_state is None:
                final_state = turn_state
                
            final_answer = final_state.get("final_response", "No response generated.")
            final_whiteboard = final_state.get("whiteboard") or whiteboard
            
            # 5. Persist Chat History and Sliding Window
            push_message(session_id, "user", req.message, user_id=req.user_id)
            push_message(session_id, "assistant", final_answer, agent="ResponseFormatter", user_id=req.user_id)
            save_message(session_id, req.user_id, "user", req.message)
            save_message(session_id, req.user_id, "assistant", final_answer)
            
            result_payload = {
                "session_id": session_id,
                "response": final_answer,
                "whiteboard": final_whiteboard.model_dump()
            }
            import json
            yield f"event: result\ndata: {json.dumps(result_payload)}\n\n"
            
        except Exception as e:
            import json
            yield f"event: error\ndata: {json.dumps({'detail': str(e)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")

@app.get("/api/chat/sessions/{user_id}")
def get_user_chat_sessions(user_id: str):
    """
    Returns a list of all chat sessions for a specific user, sorted by recency.
    """
    try:
        sessions = get_user_sessions(user_id)
        return {"sessions": sessions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/chat/{session_id}")
def get_chat_history(session_id: str):
    """
    Returns the complete message history for a specific chat session,
    along with its latest whiteboard state.
    """
    try:
        messages = get_session_messages(session_id)
        existing_whiteboard = load_whiteboard(session_id)
        wb_dict = existing_whiteboard.model_dump() if existing_whiteboard else None
        return {"messages": messages, "whiteboard": wb_dict}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

from src.core.config import load_config, save_config

@app.get("/api/config")
def get_config():
    """Returns the current runtime configuration."""
    return load_config()

@app.post("/api/config")
def update_config(new_config: dict):
    """Updates the runtime configuration."""
    if save_config(new_config):
        return {"status": "success", "config": new_config}
    else:
        raise HTTPException(status_code=500, detail="Failed to save configuration")

if __name__ == "__main__":
    print("Starting AnalyticsFlow API Server...")
    uvicorn.run("src.api.server:app", host="0.0.0.0", port=8000, reload=True)

