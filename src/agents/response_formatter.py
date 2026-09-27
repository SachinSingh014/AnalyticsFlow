from src.core.config import get_agent_config
import os
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from src.schemas.state_models import AgentState
from src.schemas.envelopes import InteractionToFormatterPayload, SupervisorToFormatterPayload
from src.core.middleware import capture_event

# Prompt for Out-of-Domain Rejections
REJECTION_SYSTEM_PROMPT = """You are the Response Formatter for a Data Analysis Multi-Agent system.
The user asked a question that was rejected because it is out of domain.
You will receive the 'rejection_reason' and a 'suggested_redirect'.
Your job is to write a polite, concise, and professional response to the user explaining why we cannot fulfill the request, and suggesting what they can ask instead.
Do not mention "internal systems", "JSON", or "agents". Speak directly as the AI assistant.
"""

# Prompt for Successful Analytical Results
SUCCESS_SYSTEM_PROMPT = """You are the Response Formatter for a Data Analysis Multi-Agent system.
Your output will be displayed in a terminal. Format accordingly.

## Strict Formatting Rules:
- NEVER use markdown tables. They wrap and look broken in a terminal.
- For recommendation lists: use a clean numbered list. Each item on its own line.
  Format: `N. [PRIORITY] Analysis Name — One sentence description.`
- For single numerical results: bold the number, add one line of context.
- For multiple computed facts: use a short bulleted list with `•`.
- Keep each line under 80 characters where possible.
- Use blank lines between sections for readability.
- Do NOT add visualization suggestions unless a chart_path is provided.
- Do not mention "agents", "Supervisor", or "JSON". Speak as the AI assistant.
- If formatting hints are provided (e.g., 'list'), strictly follow them.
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
        
    # Initialize the Groq model
    llm = ChatGroq(
        model=get_agent_config("formatter")["model"],
        temperature=get_agent_config("formatter")["temperature"],
        max_tokens=get_agent_config("formatter")["max_tokens"],
        
        
        api_key=os.environ.get("GROQ_API_KEY_FORMATTER"),
    )
    
    # --- Route 1: Out of Domain Rejection ---
    if isinstance(payload, InteractionToFormatterPayload):
        prompt = ChatPromptTemplate.from_messages([
            ("system", REJECTION_SYSTEM_PROMPT),
            ("human", "Rejection Reason: {reason}\nSuggested Redirect: {redirect}")
        ])
        chain = prompt | llm
        response = chain.invoke({
            "reason": payload.rejection_reason,
            "redirect": payload.suggested_redirect
        })
        return {"final_response": response.content}
        
    # --- Route 2: Successful Analytical Result ---
    elif isinstance(payload, SupervisorToFormatterPayload):
        prompt = ChatPromptTemplate.from_messages([
            ("system", SUCCESS_SYSTEM_PROMPT),
            ("human", "Analytical Goal: {goal}\nValidated Facts: {facts}\nFormatting Hint: {hint}")
        ])
        chain = prompt | llm
        response = chain.invoke({
            "goal": payload.analytical_goal,
            "facts": "\n".join(payload.validated_facts) if payload.validated_facts else "No facts found.",
            "hint": payload.output_format_hint or "None"
        })
        return {"final_response": response.content}
        
    # --- Fallback ---
    else:
        return {"final_response": "I'm sorry, I encountered an unexpected error while formatting the response."}
