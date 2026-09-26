import sys
sys.path.append(".")
from dotenv import load_dotenv
load_dotenv()
from main import build_graph

def run_test():
    graph = build_graph()
    
    print("--- FIRST TURN ---")
    state = {
        "user_original_prompt": "tell me three analysis i can do to understand the relationship between the sales rep and revenue",
        "session_id": "test_session_99",
        "action_type": None,
        "payload": None,
        "whiteboard": None,
        "final_response": None
    }
    
    config = {"configurable": {"thread_id": "test_session_99"}}
    
    final_state = graph.invoke(state, config)
    print("Assistant:", final_state.get("final_response"))
    print("Whiteboard datasets:", final_state.get("whiteboard").active_datasets if final_state.get("whiteboard") else "None")
    print("Whiteboard blockers:", final_state.get("whiteboard").current_blockers if final_state.get("whiteboard") else "None")
    
    from src.memory.sliding_window import push_message
    
    # Simulate saving the assistant's response to memory like main.py does
    push_message("test_session_99", "assistant", final_state.get("final_response"), "ResponseFormatter")
    
    print("\n--- SECOND TURN ---")
    
    # Also push the user's new message to memory
    push_message("test_session_99", "user", "do the 2nd option", "User")
    
    state = {
        "user_original_prompt": "do the 2nd option",
        "session_id": "test_session_99",
        "action_type": None,
        "payload": None,
        "whiteboard": final_state.get("whiteboard"), # carry over state
        "final_response": None
    }
    
    final_state = graph.invoke(state, config)
    print("Assistant:", final_state.get("final_response"))
    print("Whiteboard datasets:", final_state.get("whiteboard").active_datasets if final_state.get("whiteboard") else "None")
    print("Whiteboard blockers:", final_state.get("whiteboard").current_blockers if final_state.get("whiteboard") else "None")

if __name__ == "__main__":
    run_test()
