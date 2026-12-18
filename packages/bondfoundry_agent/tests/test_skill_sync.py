"""The agent's role prompts share their rules with the coding-agent skills in ``skills/``.

``scripts/ci/sync_skills.py`` copies the marked blocks from ``skills/<name>/SKILL.md`` into
the role prompts. These tests fail when a copy drifts, and show that the check catches an
edit made to the wrong copy.
"""

from __future__ import annotations

import importlib.util
import re
import shutil
from pathlib import Path
from types import ModuleType

import pytest
from bondfoundry.mcp_server.desk_server import build_desk_app
from bondfoundry.mcp_server.server import build_app
from bondfoundry_agent.agent.system_prompt import SKILL_FILE, render_system_prompt
from bondfoundry_policy import load_policy_config

_NON_TOOL_IDENTIFIERS = {"bondfoundry_agent", "rule_source", "rule_text"}
_URI_RE = re.compile(r"bondfoundry://[A-Za-z0-9_./{}<>-]+")
_SNAKE_BACKTICK_RE = re.compile(r"`([a-z][a-z0-9]*(?:_[a-z0-9]+)+)`")


def _normalize_uri(uri: str) -> str:
    return re.sub(r"\{[^}]+\}", "{}", uri)


def _registered_surface() -> tuple[set[str], set[str]]:
    desk = build_desk_app()
    governed = build_app()
    tools = {t.name for t in desk._tool_manager.list_tools()} | {
        t.name for t in governed._tool_manager.list_tools()
    }
    raw_uris = (
        {str(r.uri) for r in desk._resource_manager.list_resources()}
        | {str(r.uri) for r in governed._resource_manager.list_resources()}
        | {str(t.uri_template) for t in desk._resource_manager.list_templates()}
        | {str(t.uri_template) for t in governed._resource_manager.list_templates()}
    )
    return tools, {_normalize_uri(uri) for uri in raw_uris}


def _find_prompt_surface_drift(
    prompt_text: str, registered_tools: set[str], registered_uris: set[str]
) -> list[str]:
    problems: list[str] = []
    for uri in _URI_RE.findall(prompt_text):
        if _normalize_uri(uri) not in registered_uris:
            problems.append(f"unknown resource URI: {uri}")
    for token in _SNAKE_BACKTICK_RE.findall(prompt_text):
        if token not in _NON_TOOL_IDENTIFIERS and token not in registered_tools:
            problems.append(f"unknown tool reference: {token}")
    return problems


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "ci" / "sync_skills.py"

pytestmark = pytest.mark.skipif(
    not SCRIPT.exists() or not (ROOT / "skills").is_dir(),
    reason="needs a repository checkout with skills/ and scripts/",
)


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("sync_skills", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_role_prompts_match_skills() -> None:
    assert _load_script().sync(check=True) == []


def test_every_role_has_a_skill_with_frontmatter() -> None:
    script = _load_script()
    for skill, (role, _) in script.PAIRS.items():
        text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith(f"---\nname: {skill}\ndescription: "), skill
        assert (script.AGENT_ROLES / role).is_file(), role


def test_check_catches_an_edit_to_the_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    script = _load_script()
    shutil.copytree(ROOT / "skills", tmp_path / "skills")
    roles = tmp_path / "roles"
    shutil.copytree(script.AGENT_ROLES, roles)
    monkeypatch.setattr(script, "ROOT", tmp_path)
    monkeypatch.setattr(script, "AGENT_ROLES", roles)
    assert script.sync(check=True) == []

    copy = roles / "credit_risk_analyst.md"
    copy.write_text(
        copy.read_text(encoding="utf-8").replace("Lead with the call", "Lead with a hunch"),
        encoding="utf-8",
    )
    assert script.sync(check=True) == [
        "roles/credit_risk_analyst.md: out of date; run `make skills-sync`"
    ]
    assert script.sync(check=False) == []
    assert "Lead with the call" in copy.read_text(encoding="utf-8")


def test_rendered_prompt_carries_the_shared_rules() -> None:
    prompt = render_system_prompt(load_policy_config(ROOT / "config" / "policy.yaml"))
    assert "INJECTED_AT_LOAD" not in prompt
    assert "Every number you report comes from a tool result in this session." in prompt
    assert "Lead with the dollar exposure on the position" in prompt


def test_role_prompts_only_name_registered_tools_and_resources() -> None:
    registered_tools, registered_uris = _registered_surface()
    roles_dir = _load_script().AGENT_ROLES
    prompts = sorted(roles_dir.glob("*.md"))
    assert prompts
    for path in prompts:
        text = path.read_text(encoding="utf-8")
        drift = _find_prompt_surface_drift(text, registered_tools, registered_uris)
        assert not drift, f"{path.name}: {drift}"
        if path != SKILL_FILE:
            assert "not wired" in text.lower(), f"{path.name} must state it is not wired yet"


def test_prompt_drift_detector_flags_unknown_tool_and_uri() -> None:
    registered_tools, registered_uris = _registered_surface()
    bogus = "Call `flag_exception` and tag `bondfoundry://credit-rules/<id>`."
    problems = _find_prompt_surface_drift(bogus, registered_tools, registered_uris)
    assert "unknown tool reference: flag_exception" in problems
    assert "unknown resource URI: bondfoundry://credit-rules/<id>" in problems
