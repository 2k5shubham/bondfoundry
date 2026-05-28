"""FastMCP factory for the BondFoundry engine.

Exposes 15 tools and 9 resources over the MCP streamable-http transport
at ``/mcp``. The agent service calls this server with two transport-
bound headers: ``X-Actor-Id`` and ``X-Tenant-Id``. Identity cannot
travel in the payload — the LLM cannot impersonate.
"""

from __future__ import annotations

import logging

from bondfoundry_policy import PolicyConfig, load_policy_config
from mcp.server.fastmcp import FastMCP

from ..config import get_settings
from .auth import install_actor_middleware
from .resources import register_resources
from .tools import register_tools

logger = logging.getLogger("bondfoundry.mcp_server.server")

SERVER_NAME = "bondfoundry-engine"
SERVER_INSTRUCTIONS = (
    "BondFoundry engine MCP. Use the bondfoundry:// resources for read-only "
    "context (KPIs, policy, instruments, portfolios, positions, trades, "
    "audit, reports). Use the registered tools to price, calculate risk, "
    "ingest curves, book trades, and generate EOD reports. Every state-"
    "changing tool routes through the policy gate — above-materiality "
    "actions return an approval envelope rather than executing; quote the "
    "verbatim rule_text + rule_source on every refusal."
)


def build_app(config: PolicyConfig | None = None) -> FastMCP:
    """Construct and configure the FastMCP app."""
    settings = get_settings()
    cfg = config or load_policy_config(settings.policy_file)

    mcp = FastMCP(
        name=SERVER_NAME,
        instructions=SERVER_INSTRUCTIONS,
        host=settings.api_host,
        port=settings.mcp_port,
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
    )
    register_tools(mcp, cfg)
    register_resources(mcp, cfg)

    # Actor + tenant identity middleware lives on the streamable-http app.
    http_app = mcp.streamable_http_app()
    install_actor_middleware(http_app)

    logger.info(
        "FastMCP app constructed",
        extra={"server_name": SERVER_NAME, "tools_registered": 15, "resources_registered": 9},
    )
    return mcp
