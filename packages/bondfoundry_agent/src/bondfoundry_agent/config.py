"""Agent service settings (env-driven)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["dev", "staging", "prod"]


def _default_environment() -> Environment:
    raw = os.environ.get("BONDFOUNDRY_ENV", "dev").lower()
    if raw not in {"dev", "staging", "prod"}:
        return "dev"
    return raw  # type: ignore[return-value]


class AgentSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="BONDFOUNDRY_AGENT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    db_path: Path = Path("./data/agent.db")
    port: int = 9000
    model: str = "claude-opus-4-7"
    eval_model: str = "claude-sonnet-4-6"

    # Engine MCP endpoint — env name kept un-prefixed so docker-compose can
    # set it once across all services.
    engine_mcp_url: str = os.environ.get(
        "BONDFOUNDRY_ENGINE_MCP_URL", "http://localhost:8001/mcp"
    )
    policy_file: Path = Path(
        os.environ.get("BONDFOUNDRY_POLICY_FILE", "config/policy.yaml")
    )

    environment: Environment = "dev"

    def __init__(self, **kwargs):
        if "environment" not in kwargs and "BONDFOUNDRY_AGENT_ENVIRONMENT" not in os.environ:
            kwargs["environment"] = _default_environment()
        super().__init__(**kwargs)


def load_agent_settings() -> AgentSettings:
    return AgentSettings()
