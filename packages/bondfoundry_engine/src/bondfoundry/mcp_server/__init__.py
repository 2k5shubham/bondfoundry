"""BondFoundry MCP server — the agent's only path into the engine.

The agent service calls into this MCP server over HTTP. Identity is
bound to the transport (``X-Actor-Id`` + ``X-Tenant-Id`` headers); the
LLM cannot impersonate.
"""

from .server import build_app

__all__ = ["build_app"]
