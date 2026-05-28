"""Console-script entry point for ``bondfoundry-mcp``."""

from __future__ import annotations

from .server import build_app


def run() -> None:
    """Run the FastMCP app under uvicorn on the configured MCP port."""
    from bondfoundry.observability import init_tracing
    from bondfoundry.observability.instrumentation import instrument_httpx

    init_tracing("bondfoundry-engine-mcp")
    instrument_httpx()

    mcp = build_app()
    # FastMCP's run() method picks up host/port from the constructor.
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    run()
