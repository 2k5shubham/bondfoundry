"""Keep the shared text of the coding-agent skills and the agent-service roles in step.

    uv run python scripts/ci/sync_skills.py          # rewrite stale copies
    uv run python scripts/ci/sync_skills.py --check  # exit 1 if any copy is stale

The Claude Code / Codex skills in ``skills/<name>/SKILL.md`` and the agent service's role
prompts in ``packages/bondfoundry_agent/src/bondfoundry_agent/skills/*.md`` describe the same
three roles for different harnesses, so most of their text differs. The parts that must not
drift (the honesty and policy-gate rules, how each role states its verdict) sit between
markers::

    <!-- sync:NAME begin: edit in skills/<owner>/SKILL.md, then run `make skills-sync` -->
    ...
    <!-- sync:NAME end -->

The file named after ``edit in`` owns the block. This script copies the owner's block into
every other file that has a block of the same name. The agent package keeps its own copy
because its wheel and container image do not include the repository's ``skills/`` folder.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AGENT_ROLES = ROOT / "packages/bondfoundry_agent/src/bondfoundry_agent/skills"

# Coding-agent skill -> agent-service role prompt, and the blocks each pair must share.
PAIRS: dict[str, tuple[str, tuple[str, ...]]] = {
    "bond-quant-analyst": ("bond_quant_analyst.md", ("desk-rules", "quant-presentation")),
    "credit-risk-analyst": ("credit_risk_analyst.md", ("desk-rules", "credit-verdict")),
    "mnpi-compliance-reviewer": (
        "mnpi_compliance_reviewer.md",
        ("desk-rules", "mnpi-indicators", "mnpi-verdict"),
    ),
}

BLOCK_RE = re.compile(
    r"(?P<begin><!-- sync:(?P<name>[a-z0-9-]+) begin: edit in (?P<owner>\S+), then run "
    r"`make skills-sync` -->\n)(?P<body>.*?)(?P<end><!-- sync:(?P=name) end -->)",
    re.S,
)


def managed_files() -> list[Path]:
    files: list[Path] = []
    for skill, (role, _) in PAIRS.items():
        files += [ROOT / "skills" / skill / "SKILL.md", AGENT_ROLES / role]
    return files


def blocks(text: str) -> dict[str, re.Match[str]]:
    return {m["name"]: m for m in BLOCK_RE.finditer(text)}


def sync(check: bool) -> list[str]:
    """Return a list of problems; rewrite stale files unless ``check``."""
    problems: list[str] = []
    texts = {path: path.read_text(encoding="utf-8") for path in managed_files()}

    for skill, (role, names) in PAIRS.items():
        for path in (ROOT / "skills" / skill / "SKILL.md", AGENT_ROLES / role):
            missing = set(names) - set(blocks(texts[path]))
            if missing:
                problems.append(f"{path.relative_to(ROOT)}: missing sync blocks {sorted(missing)}")

    canonical: dict[str, re.Match[str]] = {}
    for path, text in texts.items():
        for name, match in blocks(text).items():
            owner = ROOT / match["owner"]
            if owner not in texts:
                problems.append(f"{path.relative_to(ROOT)}: block {name} names unknown owner")
                continue
            own = blocks(texts[owner]).get(name)
            if own is None:
                problems.append(f"{match['owner']}: owns block {name} but does not contain it")
            elif name in canonical and canonical[name]["owner"] != match["owner"]:
                problems.append(f"block {name} has two owners")
            else:
                canonical[name] = own
    if problems:
        return problems

    for path, text in texts.items():

        def repl(m: re.Match[str]) -> str:
            src = canonical[m["name"]]
            return src["begin"] + src["body"] + m["end"]

        new = BLOCK_RE.sub(repl, text)
        if new != text:
            rel = path.relative_to(ROOT)
            if check:
                problems.append(f"{rel}: out of date; run `make skills-sync`")
            else:
                path.write_text(new, encoding="utf-8")
                print(f"updated {rel}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--check", action="store_true", help="fail instead of rewriting")
    args = parser.parse_args()
    problems = sync(check=args.check)
    for problem in problems:
        print(f"FAIL {problem}", file=sys.stderr)
    if not problems:
        print(f"ok   {len(managed_files())} skill and role files share their sync blocks")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
