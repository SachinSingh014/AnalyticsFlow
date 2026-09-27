import os
import sys
import uuid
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

@app.post("/api/chat")
def chat_endpoint(req: ChatRequest):
    """
    Primary chat endpoint. Sends a user message into the LangGraph state machine,
    saves the history, and returns the AI's response.
    """
    global graph_app
    if not graph_app:
        raise HTTPException(status_code=500, detail="Graph not initialized")
        
    session_id = req.session_id
    if not session_id:
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        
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
        # 4. Invoke LangGraph
        result_state = graph_app.invoke(turn_state, config={"recursion_limit": 20})
        final_answer = result_state.get("final_response", "No response generated.")
        
        # 5. Persist Chat History and Sliding Window
        push_message(session_id, "user", req.message, user_id=req.user_id)
        push_message(session_id, "assistant", final_answer, agent="ResponseFormatter", user_id=req.user_id)
        save_message(session_id, req.user_id, "user", req.message)
        save_message(session_id, req.user_id, "assistant", final_answer)
        
        return {
            "session_id": session_id,
            "response": final_answer,
            "whiteboard": result_state["whiteboard"].model_dump()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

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

if __name__ == "__main__":
    print("Starting AnalyticsFlow API Server...")
    uvicorn.run("src.api.server:app", host="0.0.0.0", port=8000, reload=True)

