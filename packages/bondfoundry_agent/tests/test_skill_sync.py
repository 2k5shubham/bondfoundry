"""The agent's role prompts share their rules with the coding-agent skills in ``skills/``.

``scripts/ci/sync_skills.py`` copies the marked blocks from ``skills/<name>/SKILL.md`` into
the role prompts. These tests fail when a copy drifts, and show that the check catches an
edit made to the wrong copy.
"""

from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path
from types import ModuleType

import pytest
from bondfoundry_agent.agent.system_prompt import render_system_prompt
from bondfoundry_policy import load_policy_config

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
