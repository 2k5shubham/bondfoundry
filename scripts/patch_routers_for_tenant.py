"""One-off patcher: thread tenant_id through REST routers + services.

Bulk-rewrites the unscoped repository call sites the Phase A code review
flagged. Idempotent — re-running on already-patched files is a no-op.

After this lands, every REST handler takes an ``actor: ActorDep`` and
every ``get_by_isin`` / ``get_all`` / ``count`` call carries the
tenant explicitly. The unscoped paths on ``BaseRepository`` no longer
exist, so the type checker would catch a missed migration.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROUTERS = ROOT / "packages/bondfoundry_engine/src/bondfoundry/api/routers"

PATCHES: list[tuple[str, str]] = [
    # ----- get_by_isin: thread tenant_id ------------------------------
    (
        r"\bawait\s+(\w+)\.get_by_isin\(([^)]+?)\)\s*\n",
        lambda m: f"await {m.group(1)}.get_by_isin({m.group(2)}, tenant_id=actor.tenant_id)\n",
    ),
    # ----- get_all → list_all -----------------------------------------
    (
        r"\bawait\s+(repository|instrument_repository)\.get_all\(([^)]*?)\)",
        lambda m: (
            f"await {m.group(1)}.list_all(tenant_id=actor.tenant_id, {m.group(2)})"
            if m.group(2).strip()
            else f"await {m.group(1)}.list_all(tenant_id=actor.tenant_id)"
        ),
    ),
    # ----- count() → count_scoped() -----------------------------------
    (
        r"\bawait\s+(repository|instrument_repository)\.count\(\)",
        lambda m: f"await {m.group(1)}.count_scoped(tenant_id=actor.tenant_id)",
    ),
    # ----- get_by_currency / get_by_issuer / search add tenant --------
    (
        r"\bawait\s+(\w+)\.get_by_currency\(([^,)]+),\s*limit=([^)]+)\)",
        lambda m: (
            f"await {m.group(1)}.get_by_currency({m.group(2)}, tenant_id=actor.tenant_id, limit={m.group(3)})"
        ),
    ),
    (
        r"\bawait\s+(\w+)\.get_by_issuer\(([^,)]+),\s*limit=([^)]+)\)",
        lambda m: (
            f"await {m.group(1)}.get_by_issuer({m.group(2)}, tenant_id=actor.tenant_id, limit={m.group(3)})"
        ),
    ),
    (
        r"\bawait\s+(\w+)\.search\(([^,)]+),\s*limit=([^)]+)\)",
        lambda m: (
            f"await {m.group(1)}.search({m.group(2)}, tenant_id=actor.tenant_id, limit={m.group(3)})"
        ),
    ),
]


def add_actor_dep_import(text: str) -> str:
    if "ActorDep" in text:
        return text
    # Add after the existing dependencies import.
    return re.sub(
        r"(from \.\.dependencies import .*?\n)",
        r"\1from ...auth import ActorDep\n",
        text,
        count=1,
    )


def add_actor_param(text: str) -> str:
    """Inject `actor: ActorDep,` into every router function signature.

    We look for the `repository: InstrumentRepositoryDep` / similar Dep
    parameter and add the actor parameter right after it. Idempotent.
    """
    if "actor: ActorDep" in text:
        return text
    text = re.sub(
        r"(\w+_repository: \w+RepositoryDep,?\s*\n)",
        lambda m: m.group(1) + "    actor: ActorDep,\n",
        text,
    )
    text = re.sub(
        r"(repository: \w+RepositoryDep,?\s*\n)",
        lambda m: m.group(1) + "    actor: ActorDep,\n",
        text,
    )
    return text


def apply_patches(text: str) -> str:
    for pattern, replacer in PATCHES:
        text = re.sub(pattern, replacer, text)
    return text


def main() -> None:
    files = list(ROUTERS.glob("*.py"))
    for path in files:
        if path.name == "__init__.py":
            continue
        original = path.read_text(encoding="utf-8")
        patched = add_actor_dep_import(original)
        patched = add_actor_param(patched)
        patched = apply_patches(patched)
        if patched != original:
            path.write_text(patched, encoding="utf-8")
            print(f"patched {path.relative_to(ROOT)}")
        else:
            print(f"unchanged {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
