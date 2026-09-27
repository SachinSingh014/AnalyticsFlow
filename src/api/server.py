from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from src.memory.chat_history_db import get_session_messages, get_user_sessions
import uvicorn

app = FastAPI(title="AnalyticsFlow API")

# Setup CORS to allow the React frontend to communicate with this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    Returns the complete message history for a specific chat session.
    """
    try:
        messages = get_session_messages(session_id)
        return {"messages": messages}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    print("Starting AnalyticsFlow API Server...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
