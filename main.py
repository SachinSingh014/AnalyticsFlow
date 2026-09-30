import os
import sys
from dotenv import load_dotenv

# Force UTF-8 encoding for Windows terminals to prevent 'charmap' crashes
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# LangGraph imports
from langgraph.graph import StateGraph, START, END

# Import schemas and nodes
from src.schemas.state_models import AgentState, WhiteboardState
from src.agents.interaction import interaction_node
from src.agents.context_hydrator import context_hydrator_node
from src.agents.supervisor import supervisor_node
from src.agents.data_strategist import data_strategist_node
from src.agents.code_executor import code_executor_node
from src.agents.chart_node import chart_node
from src.agents.report_agent import report_agent_node
from src.agents.memory_manager import memory_manager_node
from src.agents.validation import validation_node
from src.agents.response_formatter import formatter_node
from src.agents.semantic_retriever import semantic_retriever_node
from src.core.middleware import start_trace, set_root_span, set_session_id
from src.memory.checkpointer import load_whiteboard
from src.memory.sliding_window import push_message
from src.memory.chat_history_db import save_message
from src.core.connections import seed_dataset_registry

# ---------------------------------------------------------
# Routing Functions (Conditional Edges)
# ---------------------------------------------------------

def route_interaction(state: AgentState) -> str:
    """Route after Interaction Agent: analytical goals go to Context Hydrator, rejections to Formatter."""
    action = state.get("action_type")
    if action == "execute_analytical_goal":
        return "context_hydrator"
    elif action == "reject_out_of_domain":
        return "formatter"
    return "formatter"  # Fallback


def route_supervisor(state: AgentState) -> str:
    """
    Route after Supervisor decision.
    """
    action = state.get("action_type")
    if action == "supervisor_loop":
        return "supervisor"
    elif action == "delegate_to_memory_manager":
        return "memory_manager"
    elif action == "delegate_to_data_strategist":
        return "data_strategist"
    elif action == "delegate_to_code_executor":
        return "code_executor"
    elif action == "delegate_to_semantic_retriever":
        return "semantic_retriever"
    elif action == "delegate_to_chart_tool":
        return "chart_tool"
    elif action == "delegate_to_report_agent":
        return "report_agent"
    elif action == "delegate_to_validator":
        return "validator"
    elif action == "delegate_to_formatter":
        return "formatter"
    elif action == "task_complete":
        return END
    return END  # Fallback


def route_child_agent(state: AgentState) -> str:
    """
    After Code Executor or Validator completes, always return to Supervisor for evaluation.
    """
    action = state.get("action_type")
    if action == "supervisor_loop":
        return "supervisor"
    return "supervisor"


# ---------------------------------------------------------
# Graph Builder
# ---------------------------------------------------------

def build_graph():
    """Builds and compiles the full LangGraph workflow."""
    workflow = StateGraph(AgentState)

    # Add all nodes
    workflow.add_node("interaction",       interaction_node)
    workflow.add_node("context_hydrator",  context_hydrator_node)
    workflow.add_node("supervisor",        supervisor_node)
    workflow.add_node("memory_manager",    memory_manager_node)
    workflow.add_node("data_strategist",   data_strategist_node)
    workflow.add_node("code_executor",     code_executor_node)
    workflow.add_node("chart_tool",        chart_node)
    workflow.add_node("report_agent",      report_agent_node)
    workflow.add_node("validator",          validation_node)
    workflow.add_node("formatter",          formatter_node)
    workflow.add_node("semantic_retriever", semantic_retriever_node)

    # Entry point
    workflow.add_edge(START, "interaction")

    # Interaction → Context Hydrator (analytical) or Formatter (rejected)
    workflow.add_conditional_edges(
        "interaction",
        route_interaction,
        {
            "context_hydrator": "context_hydrator",
            "formatter":        "formatter",
        }
    )

    # Context Hydrator → Supervisor (always, it's a pass-through that enriches state)
    workflow.add_edge("context_hydrator", "supervisor")
    # Supervisor -> dynamic routing
    workflow.add_conditional_edges(
        "supervisor",
        route_supervisor,
        {
            "supervisor":       "supervisor",
            "memory_manager":   "memory_manager",
            "data_strategist":  "data_strategist",
            "code_executor":       "code_executor",
            "semantic_retriever":  "semantic_retriever",
            "chart_tool":          "chart_tool",
            "report_agent":     "report_agent",
            "validator":        "validator",
            "formatter":        "formatter",
            END: END,
        }
    )

    # Memory Manager -> back to Supervisor (then continues with analysis task)
    workflow.add_conditional_edges(
        "memory_manager",
        route_child_agent,
        {"supervisor": "supervisor"}
    )

    # Data Strategist -> back to Supervisor
    workflow.add_conditional_edges(
        "data_strategist",
        route_child_agent,
        {"supervisor": "supervisor"}
    )

    # Code Executor → back to Supervisor
    workflow.add_conditional_edges(
        "code_executor",
        route_child_agent,
        {"supervisor": "supervisor"}
    )

    # Semantic Retriever → back to Supervisor
    workflow.add_conditional_edges(
        "semantic_retriever",
        route_child_agent,
        {"supervisor": "supervisor"}
    )

    # Chart Tool -> back to Supervisor
    workflow.add_conditional_edges(
        "chart_tool",
        route_child_agent,
        {"supervisor": "supervisor"}
    )

    # Report Agent -> back to Supervisor
    workflow.add_conditional_edges(
        "report_agent",
        route_child_agent,
        {"supervisor": "supervisor"}
    )

    # Validator → back to Supervisor
    workflow.add_conditional_edges(
        "validator",
        route_child_agent,
        {"supervisor": "supervisor"}
    )

    # Formatter → End
    workflow.add_edge("formatter", END)

    return workflow.compile()


# ---------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------

def main():
    load_dotenv()

    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print("Compiling LangGraph Workflow...")
    seed_dataset_registry()
    app = build_graph()

    while True:
        print("\n" + "=" * 50)
        print(" DataAnalysisAgent V1 - Main Menu")
        print("=" * 50)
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
            # ── Generate session_id ONCE for the full chat ──────────────────────
            # A new trace_id is created per message for granular logging;
            # session_id stays fixed so whiteboard & sliding window persist.
            import uuid
            session_id = f"sess_{uuid.uuid4().hex[:12]}"
            set_session_id(session_id)
            print(f"\n[New chat session started: {session_id}]")
            print("Type 'exit' or 'quit' at any time to return to the main menu.\n")
            print("Hello, how can I help you today?")

            # ── Inner multi-turn loop ────────────────────────────────────────────
            while True:
                user_input = input("You: ").strip()

                if not user_input:
                    continue
                if user_input.lower() in ("exit", "quit", "back"):
                    print("[Chat ended. Returning to main menu.]\n")
                    break

                # Per-message trace — fresh ID each turn, same session
                trace_id     = start_trace()
                root_span_id = f"span_root_{trace_id[-8:]}"
                set_root_span(root_span_id)

                print(f"\n[System: Routing request through Interaction Agent...]")
                print(f"[Trace ID: {trace_id}]\n")

                # Reload whiteboard from Redis so previous turn state carries over
                existing_whiteboard = load_whiteboard(session_id)
                if existing_whiteboard and existing_whiteboard.current_goal:
                    print(f"[Memory: Resumed whiteboard — goal: '{existing_whiteboard.current_goal}']")
                whiteboard = existing_whiteboard or WhiteboardState()

                # Build graph state for this turn
                turn_state: AgentState = {
                    "session_id":           session_id,
                    "user_id":              "user_sachin_7749",
                    "user_original_prompt": user_input,
                    "action_type":          None,
                    "payload":              None,
                    "whiteboard":           whiteboard,
                    "final_response":       None,
                }

                try:
                    result_state = app.invoke(
                        turn_state,
                        config={"recursion_limit": 20}  # Safety cap on Supervisor loops
                    )
                    final_answer = result_state.get("final_response", "No response generated.")
                    print("Agent:", final_answer)

                    # Persist this turn to the sliding window (triggers Layer 2 rolling summary if window is full)
                    push_message(session_id, "user",      user_input,   user_id=turn_state["user_id"])
                    push_message(session_id, "assistant", final_answer, agent="ResponseFormatter", user_id=turn_state["user_id"])
                    
                    # Persist raw UI chat history to MongoDB
                    save_message(session_id, turn_state["user_id"], "user", user_input)
                    save_message(session_id, turn_state["user_id"], "assistant", final_answer)

                except Exception as e:
                    print(f"An error occurred during graph execution: {e}")
                    print("[You can continue the conversation or type 'exit' to go back.]")

        else:
            print("Invalid choice. Please select 1, 2, or 3.")


if __name__ == "__main__":
    main()
