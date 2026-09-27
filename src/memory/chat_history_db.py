import datetime
from src.core.connections import get_mongo_db

COLLECTION_NAME = "chat_history"

def save_message(session_id: str, user_id: str, role: str, content: str, metadata: dict = None) -> str:
    """
    Saves a raw chat message to the MongoDB chat_history collection.
    
    Args:
        session_id: Unique identifier for the chat session.
        user_id: Unique identifier for the user.
        role: "user" or "assistant"
        content: The text content of the message.
        metadata: Optional dictionary of extra information (e.g., active_datasets, charts).
        
    Returns:
        The string representation of the inserted document's ObjectId.
    """
    db = get_mongo_db()
    col = db[COLLECTION_NAME]
    
    doc = {
        "session_id": session_id,
        "user_id": user_id,
        "role": role,
        "content": content,
        "metadata": metadata or {},
        "timestamp": datetime.datetime.utcnow()
    }
    
    result = col.insert_one(doc)
    return str(result.inserted_id)

def get_session_messages(session_id: str) -> list[dict]:
    """
    Retrieves all messages for a specific session in chronological order.
    
    Returns:
        A list of dictionaries representing the messages.
    """
    db = get_mongo_db()
    col = db[COLLECTION_NAME]
    
    # Sort by timestamp ascending
    cursor = col.find({"session_id": session_id}, {"_id": 0}).sort("timestamp", 1)
    return list(cursor)

def get_user_sessions(user_id: str) -> list[dict]:
    """
    Retrieves a list of unique session_ids for a user, sorted by most recent first.
    This can be used to populate the UI sidebar.
    """
    db = get_mongo_db()
    col = db[COLLECTION_NAME]
    
    # Use aggregation to group by session_id and find the max timestamp for each
    pipeline = [
        {"$match": {"user_id": user_id}},
        {
            "$group": {
                "_id": "$session_id",
                "last_active": {"$max": "$timestamp"},
                "first_message": {"$first": "$content"} # Naive preview snippet
            }
        },
        {"$sort": {"last_active": -1}}
    ]
    
    results = list(col.aggregate(pipeline))
    
    # Clean up the output format
    sessions = []
    for r in results:
        sessions.append({
            "session_id": r["_id"],
            "last_active": r["last_active"],
            "preview": r["first_message"][:50] + "..." if r.get("first_message") else ""
        })
        
    return sessions
