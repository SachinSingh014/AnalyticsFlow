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

from langchain_community.tools import DuckDuckGoSearchRun

# ── Singleton tool instance ───────────────────────────────────────────────────
# Instantiated once at import time; safe to share across agents since
# DuckDuckGoSearchRun holds no mutable per-request state.
web_search_tool = DuckDuckGoSearchRun()


def get_web_search_tools() -> list:
    """
    Returns the list of tools to bind to an LLM for web search capability.
    Keeping this as a list makes it easy to extend with additional tools later.
    """
    return [web_search_tool]
