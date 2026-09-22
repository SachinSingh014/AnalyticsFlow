# src/tools/__init__.py
# Central tools package — exposes reusable LangChain tools for all agents.
from src.tools.retrieval.web_search import web_search_tool, get_web_search_tools

__all__ = ["web_search_tool", "get_web_search_tools"]
