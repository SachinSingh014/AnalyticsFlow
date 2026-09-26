"""
src/tools/retrieval/web_search.py

Centralized web search tool using DuckDuckGo (no API key required).

This module provides a ready-to-bind LangChain tool that any agent in the
system can import and attach to its LLM via `.bind_tools()`.

Usage:
    from src.tools.retrieval.web_search import web_search_tool, get_web_search_tools

    # Bind to an LLM
    llm_with_search = my_llm.bind_tools(get_web_search_tools())

    # Or run the tool directly
    result = web_search_tool.run("standard KPIs for retail sales data")
"""

from langchain_core.tools import tool
from langchain_community.tools import DuckDuckGoSearchRun
from src.core.middleware import capture_event

# Internal instance for the wrapper to use
_ddg_search = DuckDuckGoSearchRun()


@tool
@capture_event(agent_name="WebSearchTool", action_type="TOOL_CALL")
def duckduckgo_search(query: str) -> str:
    """Search the web for information using DuckDuckGo."""
    return _ddg_search.run(query)


def get_web_search_tools() -> list:
    """
    Returns the list of tools to bind to an LLM for web search capability.
    Keeping this as a list makes it easy to extend with additional tools later.
    """
    return [duckduckgo_search]
