import json
from src.core.connections import get_mongo_db
db = get_mongo_db()
session_id = 'sess_608d0cf0763d'
doc = db['sliding_window'].find_one({'session_id': session_id})
print('\nSLIDING WINDOW:')
print(json.dumps(doc.get('messages', []) if doc else [], indent=2))
history = list(db['chat_history'].find({'session_id': session_id}).sort('timestamp', 1))
print('\nCHAT HISTORY (Last 10):')
for h in history[-10:]:
    print(h.get('role', '').upper() + ': ' + h.get('content', '')[:300])
