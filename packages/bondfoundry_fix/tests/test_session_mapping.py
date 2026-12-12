"""Session-mapping resolver tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from bondfoundry_fix.session_mapping import FixSession, SessionMapping, load_sessions


def test_resolve_returns_session():
    mapping = SessionMapping(
        [
            FixSession(
                sender_comp_id="OMS01",
                target_comp_id="BONDFOUNDRY",
                tenant_id="demo",
                portfolio_id="demo:treasury",
                fix_actor_id="engine:fix:oms01",
            ),
        ]
    )
    sess = mapping.resolve("OMS01", "BONDFOUNDRY")
    assert sess is not None
    assert sess.tenant_id == "demo"


def test_unknown_pair_rejected():
    mapping = SessionMapping([])
    with pytest.raises(PermissionError):
        mapping.require("UNKNOWN", "BONDFOUNDRY")


def test_load_sessions_from_yaml(tmp_path: Path):
    cfg = tmp_path / "fix.yaml"
    cfg.write_text(
        "sessions:\n"
        "  - sender_comp_id: OMS01\n"
        "    target_comp_id: BONDFOUNDRY\n"
        "    tenant_id: demo\n"
        "    portfolio_id: demo:treasury\n"
        "    fix_actor_id: engine:fix:oms01\n"
        "    allowed_tools: [create_trade]\n"
    )
    mapping = load_sessions(cfg)
    assert len(mapping) == 1
    sess = mapping.require("OMS01", "BONDFOUNDRY")
    assert "create_trade" in sess.allowed_tools
