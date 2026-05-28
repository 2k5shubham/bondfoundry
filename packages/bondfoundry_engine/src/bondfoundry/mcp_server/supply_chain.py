"""MCP server allowlist + manifest pinning (AIR-SEC-26).

Reads ``config/mcp-allowlist.yaml``:

```yaml
servers:
  - url: http://localhost:8001/mcp
    name: bondfoundry-engine
    manifest_sha256: 0123abcd...
    notes: "Default engine MCP server."
```

On agent ``init_pool()``, the agent fetches each configured server's
manifest, computes the sha256 of the canonical-JSON tool list, and
verifies against the allowlist entry. Mismatch → refuse to connect.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class AllowlistEntry:
    url: str
    name: str
    manifest_sha256: str
    notes: str = ""


class SupplyChainViolation(Exception):
    pass


def load_allowlist(path: Path | None = None) -> list[AllowlistEntry]:
    p = path or Path(os.environ.get("BONDFOUNDRY_MCP_ALLOWLIST", "config/mcp-allowlist.yaml"))
    if not p.exists():
        return []
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return [
        AllowlistEntry(
            url=item["url"],
            name=item["name"],
            manifest_sha256=item["manifest_sha256"],
            notes=item.get("notes", ""),
        )
        for item in (data.get("servers") or [])
    ]


def manifest_sha256(tools: list[dict]) -> str:
    """sha256 of the canonical-JSON tool list.

    Use this both to publish a server's manifest hash and to verify a
    fetched manifest matches the allowlist.
    """
    names = sorted({t["name"] for t in tools if "name" in t})
    canonical = json.dumps(names, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_server(url: str, tools: list[dict], allowlist: list[AllowlistEntry]) -> None:
    """Raise ``SupplyChainViolation`` if (url, tools) doesn't match the allowlist."""
    entry = next((e for e in allowlist if e.url == url), None)
    if entry is None:
        raise SupplyChainViolation(f"MCP server {url!r} not in allowlist")
    actual = manifest_sha256(tools)
    if actual != entry.manifest_sha256:
        raise SupplyChainViolation(
            f"MCP server {url!r} manifest hash mismatch: "
            f"expected {entry.manifest_sha256}, got {actual}"
        )


__all__ = [
    "AllowlistEntry",
    "SupplyChainViolation",
    "load_allowlist",
    "manifest_sha256",
    "verify_server",
]
