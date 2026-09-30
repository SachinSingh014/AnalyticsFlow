import os
import sys
import uuid
import json
from contextlib import asynccontextmanager
from pydantic import BaseModel
from typing import Optional
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import shutil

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
            yield f"event: result\ndata: {json.dumps(result_payload)}\n\n"
            
        except Exception as e:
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


# ─── Upload & Ingestion Endpoint ──────────────────────────────────────────────

UPLOAD_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data", "mock"
)
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/api/upload")
async def upload_and_ingest(file: UploadFile = File(...), user_id: str = Form(default="default_user")):
    """
    Accepts a file upload from the UI, saves it to data/mock/,
    runs the ingestion pipeline to embed & index it,
    then syncs metadata + aliases to MongoDB so agents can discover it immediately.
    """
    import asyncio
    from concurrent.futures import ThreadPoolExecutor

    ALLOWED_EXTENSIONS = {".pdf", ".xlsx", ".xls", ".csv", ".txt", ".doc", ".docx"}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # 1. Save the uploaded file
    dest_path = os.path.join(UPLOAD_DIR, file.filename)
    try:
        with open(dest_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    # 2. Run ingestion pipeline in a thread pool (it's CPU-bound / sync)
    def _run_ingestion():
        from data_ingestion.pipeline import ingest
        from data_ingestion.vector_store.qdrant_store import close_qdrant_client
        try:
            result = ingest(dest_path)
            return result
        finally:
            close_qdrant_client()

    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor() as pool:
        ingest_result = await loop.run_in_executor(pool, _run_ingestion)

    if ingest_result.get("status") == "SKIPPED":
        return {
            "status": "already_exists",
            "message": f"'{file.filename}' was already ingested.",
            "dataset_id": ingest_result.get("dataset_id"),
            "filename": file.filename,
        }

    # 3. Sync metadata + generate LLM aliases in MongoDB
    def _run_sync():
        from scripts.sync_sqlite_to_mongo import sync_metadata
        sync_metadata()

    with ThreadPoolExecutor() as pool:
        await loop.run_in_executor(pool, _run_sync)

    return {
        "status": "success",
        "message": f"'{file.filename}' ingested and registered successfully.",
        "dataset_id": ingest_result.get("dataset_id"),
        "filename": file.filename,
        "chunks_indexed": ingest_result.get("rag_reference", {}).get("chunk_count", 0)
            if isinstance(ingest_result.get("rag_reference"), dict) else 0,
    }


@app.get("/api/datasets")
def get_all_datasets():
    """
    Returns a list of all successfully ingested datasets from MongoDB.
    """
    from src.core.connections import get_mongo_db
    try:
        db = get_mongo_db()
        col = db["dataset_metadata"]
        # Exclude _id to avoid serialization issues
        datasets = list(col.find({}, {"_id": 0}).sort("updated_at", -1))
        return {"datasets": datasets}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    print("Starting AnalyticsFlow API Server...")
    uvicorn.run("src.api.server:app", host="0.0.0.0", port=8000, reload=True)

