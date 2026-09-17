import os
import sys
from dotenv import load_dotenv

# LangGraph imports
from langgraph.graph import StateGraph, START, END

# Import schemas and nodes
from src.schemas.state_models import AgentState
from src.agents.interaction import interaction_node
from src.agents.supervisor import supervisor_node
from src.agents.response_formatter import formatter_node
from src.core.middleware import start_trace, set_root_span

def route_interaction(state: AgentState) -> str:
    """
    Conditional edge routing logic based on the Interaction Agent's decision.
    """
    action = state.get("action_type")
    if action == "execute_analytical_goal":
        return "supervisor"
    elif action == "reject_out_of_domain":
        return "formatter"
    else:
        # Fallback just in case
        return "formatter"

def build_graph() -> StateGraph:
    """
    Builds the LangGraph workflow.
    """
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("interaction", interaction_node)
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("formatter", formatter_node)
    
    # Add edges
    workflow.add_edge(START, "interaction")
    
    # Conditional routing from interaction
    workflow.add_conditional_edges(
        "interaction",
        route_interaction,
        {
            "supervisor": "supervisor",
            "formatter": "formatter"
        }
    )
    
    # Finish edges
    workflow.add_edge("supervisor", END)
    workflow.add_edge("formatter", END)
    
    return workflow.compile()

def main():
    # Load environment variables (.env)
    load_dotenv()
    
    # Ensure GROQ API key is present
    if not os.getenv("GROQ_API_KEY"):
        print("Error: GROQ_API_KEY not found in environment or .env file.")
        sys.exit(1)
        
    print("Compiling LangGraph Workflow...")
    app = build_graph()
    
    while True:
        print("\n" + "="*50)
        print(" DataAnalysisAgent V1 - Main Menu")
        print("="*50)
        print("1. New Chat")
        print("2. Resume Old Chat (Not Available)")
        print("3. Exit")
        
        choice = input("\nEnter your choice (1-3): ").strip()
        
        if choice == "3":
            print("Exiting. Goodbye!")
            break
        elif choice == "2":
            print("Resume Old Chat is currently Not Available.")
            continue
        elif choice == "1":
            print("\nHello, how can I help you today?")
            
            # Simple interaction loop for a single query (for now)
            user_input = input("You: ").strip()
            if not user_input:
                continue
                
            # Generate a fresh trace_id and a global root span for this request.
            # All LangGraph nodes will inherit root_span_id as their parent,
            # ensuring the waterfall is properly linked end-to-end.
            trace_id = start_trace()
            root_span_id = f"span_root_{trace_id[-8:]}"
            set_root_span(root_span_id)
            print(f"\n[System: Routing request through Interaction Agent...]")
            print(f"[Trace ID: {trace_id}]\n")
            
            # Initialize the state
            initial_state = {
                "user_original_prompt": user_input
            }
            
            try:
                # Invoke the LangGraph workflow
                result_state = app.invoke(initial_state)
                
                # Print the final response
                print("Agent:", result_state.get("final_response", "No response generated."))
            except Exception as e:
                print(f"An error occurred during graph execution: {e}")
                
        else:
            print("Invalid choice. Please select 1, 2, or 3.")

if __name__ == "__main__":
    main()
