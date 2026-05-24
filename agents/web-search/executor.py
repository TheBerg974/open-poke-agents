"""
executor.py — Web Search sub-agent executor.

Expected tool_input keys:
    query       (str) — search query
    num_results (int) — number of results to return (default 5)

Returns a dict with:
    results — list of {title, snippet, url}
    query   — the original query
"""

from __future__ import annotations

import os
from typing import Any


async def execute(tool_input: dict[str, Any]) -> dict[str, Any]:
    query: str = tool_input["query"]
    num_results: int = min(tool_input.get("num_results", 5), 10)

    # ------------------------------------------------------------------ #
    # Replace the stub below with a real search API call.                 #
    # Supported backends:                                                 #
    #   - Google Custom Search: set GOOGLE_CSE_API_KEY + GOOGLE_CSE_CX   #
    #   - Brave Search:         set BRAVE_SEARCH_API_KEY                  #
    #   - Tavily:               set TAVILY_API_KEY                        #
    # ------------------------------------------------------------------ #
    api_key = (
        os.getenv("GOOGLE_CSE_API_KEY")
        or os.getenv("BRAVE_SEARCH_API_KEY")
        or os.getenv("TAVILY_API_KEY")
    )

    if not api_key:
        # Stub / dev mode — return simulated results.
        return {
            "query": query,
            "results": [
                {
                    "title": f"[STUB] Result {i + 1} for '{query}'",
                    "snippet": "This is a stub result. Configure a search API key to get real results.",
                    "url": f"https://example.com/result-{i + 1}",
                }
                for i in range(num_results)
            ],
        }

    # Production path — wire in your preferred search API client here.
    raise NotImplementedError(
        "Search API integration not yet implemented. "
        "Set GOOGLE_CSE_API_KEY, BRAVE_SEARCH_API_KEY, or TAVILY_API_KEY."
    )
