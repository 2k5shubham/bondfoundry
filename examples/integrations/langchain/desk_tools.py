"""LangChain / LangGraph + BondFoundry desk MCP server via langchain-mcp-adapters.

    uv run --with langchain-mcp-adapters python examples/integrations/langchain/desk_tools.py --smoke
    ANTHROPIC_API_KEY=... uv run --with langchain-mcp-adapters --with langgraph \\
        --with langchain-anthropic python examples/integrations/langchain/desk_tools.py

``--smoke`` needs no API key: the MCP tools are loaded as LangChain
``BaseTool`` objects and invoked directly. Without ``--smoke`` a LangGraph
ReAct agent (Claude via langchain-anthropic; set ANTHROPIC_MODEL to pin a
model) answers a desk question with them.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient

# The server runs in the repo's own environment (mcp 1.x), independent of the
# framework's dependencies.
REPO = Path(__file__).resolve().parents[3]

CONNECTIONS = {
    "bondfoundry": {
        "transport": "stdio",
        "command": "uv",
        "args": ["run", "--quiet", "--directory", str(REPO), "bondfoundry-mcp", "--mode", "desk"],
    }
}

QUESTION = (
    "As of 2025-06-02 with the curve 2y 3.90%, 5y 4.00%, 10y 4.45%, 30y 4.90%: what is the "
    "key-rate DV01 profile of 10mm face of the 4.25% 15-Nov-2033 bond, and what does a +50bp "
    "twist do to it?"
)


async def smoke() -> None:
    client = MultiServerMCPClient(CONNECTIONS)
    tools = {t.name: t for t in await client.get_tools()}
    print(f"{len(tools)} LangChain tools:", ", ".join(sorted(tools)))
    out = await tools["bond_risk"].ainvoke(
        {
            "bond": {"coupon_pct": 4.25, "maturity_date": "2033-11-15"},
            "valuation_date": "2025-06-02",
            "curve": [
                {"tenor_years": 2, "rate_pct": 3.9},
                {"tenor_years": 5, "rate_pct": 4.0},
                {"tenor_years": 10, "rate_pct": 4.45},
                {"tenor_years": 30, "rate_pct": 4.9},
            ],
            "notional": 10_000_000,
            "include_key_rate_durations": True,
        }
    )
    text = out if isinstance(out, str) else json.dumps(out, default=str)
    print("bond_risk ->", text[:400])


async def run_agent() -> None:
    from langchain_anthropic import ChatAnthropic
    from langgraph.prebuilt import create_react_agent

    client = MultiServerMCPClient(CONNECTIONS)
    tools = await client.get_tools()
    model = ChatAnthropic(model=os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5"))
    agent = create_react_agent(model, tools)
    result = await agent.ainvoke({"messages": [("user", QUESTION)]})
    print(result["messages"][-1].content)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--smoke", action="store_true", help="no LLM call; exercise the MCP wiring only"
    )
    args = ap.parse_args()
    if not args.smoke and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("set ANTHROPIC_API_KEY or pass --smoke")
    asyncio.run(smoke() if args.smoke else run_agent())
