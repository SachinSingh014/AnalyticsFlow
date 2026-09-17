import os
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from src.schemas.state_models import AgentState
from src.schemas.envelopes import InteractionClassification
from src.core.middleware import capture_event

# Define the system prompt for the Interaction Agent
INTERACTION_SYSTEM_PROMPT = """You are the Interaction Agent for a Data Analysis Multi-Agent system.
Your job is to act as a strict gateway. You receive a user's prompt and must classify it into one of two categories:
1. 'execute_analytical_goal': The user is asking a data-related question, requesting an analysis, a chart, or querying a document.
2. 'reject_out_of_domain': The user is asking for something completely unrelated (e.g., creative writing, general trivia, coding a non-data app).

You must output a strict JSON classification based on the provided schema.
"""

@capture_event(agent_name="InteractionAgent", action_type="AGENT_THINKING")
def interaction_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Interaction Agent.
    """
    user_prompt = state["user_original_prompt"]
    
    # Initialize the Groq model
    llm = ChatGroq(
        model="openai/gpt-oss-20b", # Fast and capable for routing
        temperature=0.0
    )
    
    # Bind the LLM to our Pydantic schema for structured output
    structured_llm = llm.with_structured_output(InteractionClassification)
    
    # Create the prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", INTERACTION_SYSTEM_PROMPT),
        ("human", "{input}")
    ])
    
    # Create the chain
    chain = prompt | structured_llm
    
    # Invoke the chain
    result: InteractionClassification = chain.invoke({"input": user_prompt})
    
    # Extract the appropriate payload based on the action type
    action = result.action_type
    if action == "execute_analytical_goal":
        payload = result.analytical_payload
    else:
        payload = result.rejection_payload
        
    # Update the graph state
    return {
        "action_type": action,
        "payload": payload
    }
