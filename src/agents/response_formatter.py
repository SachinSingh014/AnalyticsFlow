from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from src.schemas.state_models import AgentState
from src.core.middleware import capture_event

FORMATTER_SYSTEM_PROMPT = """You are the Response Formatter for a Data Analysis Multi-Agent system.
The user asked a question that was rejected because it is out of domain.
You will receive the 'rejection_reason' and a 'suggested_redirect'.
Your job is to write a polite, concise, and professional response to the user explaining why we cannot fulfill the request, and suggesting what they can ask instead.
Do not mention "internal systems", "JSON", or "agents". Speak directly as the AI assistant.
"""

@capture_event(agent_name="ResponseFormatter", action_type="AGENT_THINKING")
def formatter_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Response Formatter Agent.
    """
    payload = state.get("payload")
    
    # If for some reason the payload is missing, fallback gracefully
    if not payload:
        return {"final_response": "I'm sorry, but I cannot assist with that request. I am specialized in data analytics."}
        
    rejection_reason = payload.rejection_reason
    suggested_redirect = payload.suggested_redirect
    
    # Initialize the Groq model
    llm = ChatGroq(
        model="openai/gpt-oss-20b", 
        temperature=0.7 # A bit of temperature for natural language formulation
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", FORMATTER_SYSTEM_PROMPT),
        ("human", "Rejection Reason: {reason}\nSuggested Redirect: {redirect}")
    ])
    
    chain = prompt | llm
    
    response = chain.invoke({
        "reason": rejection_reason,
        "redirect": suggested_redirect
    })
    
    return {
        "final_response": response.content
    }
