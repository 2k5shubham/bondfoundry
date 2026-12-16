"""Check the Claude Code / Codex plugin files with the standard library only.

    python3 scripts/ci/check_plugin.py

Checks that `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` and `.mcp.json`
parse and agree, that every skill has a SKILL.md whose `name` matches its folder and which
has a `description`, and that every command has a description. `claude plugin validate .`
is the full check; this one runs in CI without the claude CLI.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_SKILLS = {"bond-quant-analyst", "credit-risk-analyst", "mnpi-compliance-reviewer"}
errors: list[str] = []


def load(rel: str) -> dict[str, Any]:
    try:
        data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        errors.append(f"{rel}: {exc}")
        return {}
    return data if isinstance(data, dict) else {}


def frontmatter(rel: str) -> tuple[dict[str, str], str]:
    text = (ROOT / rel).read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not match:
        errors.append(f"{rel}: no YAML frontmatter")
        return {}, ""
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith(" "):
            fields[key.strip()] = value.strip()
    return fields, match.group(2)


plugin = load(".claude-plugin/plugin.json")
market = load(".claude-plugin/marketplace.json")
mcp = load(".mcp.json")

name = plugin.get("name")
if name != "bondfoundry":
    errors.append(f"plugin.json: name is {name!r}, expected 'bondfoundry'")
for field in ("description", "homepage", "license", "author"):
    if not plugin.get(field):
        errors.append(f"plugin.json: missing {field}")
for field in ("name", "owner", "plugins"):
    if field not in market:
        errors.append(f"marketplace.json: missing {field}")
entries = [p for p in market.get("plugins", []) if p.get("name") == name]
if len(entries) != 1:
    errors.append(f"marketplace.json: expected one entry named {name!r}")
elif entries[0].get("source") not in ("./", "."):
    errors.append('marketplace.json: the plugin source should be the repository root, "./"')

server = mcp.get("mcpServers", {}).get("bondfoundry")
if not server:
    errors.append(".mcp.json: no mcpServers.bondfoundry entry")
else:
    command = " ".join([server.get("command", ""), *server.get("args", [])])
    if "bondfoundry-mcp" not in command or "--mode desk" not in command:
        errors.append(".mcp.json: the server does not run `bondfoundry-mcp --mode desk`")

skills_dir = ROOT / "skills"
found = {p.name for p in skills_dir.iterdir() if p.is_dir()} if skills_dir.is_dir() else set()
for missing in sorted(EXPECTED_SKILLS - found):
    errors.append(f"skills/{missing}/SKILL.md is missing")
for skill in sorted(found):
    rel = f"skills/{skill}/SKILL.md"
    if not (ROOT / rel).is_file():
        errors.append(f"{rel} is missing")
        continue
    fields, body = frontmatter(rel)
    if fields.get("name") != skill:
        errors.append(f"{rel}: name {fields.get('name')!r} does not match its folder")
    if not fields.get("description"):
        errors.append(f"{rel}: no description")
    if len(body.splitlines()) > 150:
        errors.append(f"{rel}: over 150 lines; link to the docs instead of copying them")

commands_dir = ROOT / "commands"
for cmd in sorted(commands_dir.glob("*.md")) if commands_dir.is_dir() else []:
    if not frontmatter(f"commands/{cmd.name}")[0].get("description"):
        errors.append(f"commands/{cmd.name}: no description")

if errors:
    print("\n".join("FAIL " + e for e in errors))
    sys.exit(1)
print(f"ok   plugin {name}: {len(found)} skills, manifests and .mcp.json parse")
