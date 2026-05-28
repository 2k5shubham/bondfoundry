"""FINOS mitigation MD generators.

``render()`` produces one mi-*.md per BondFoundry mitigation following
the ``templates-for-ri-md/mi-template.md`` shape from
``finos/ai-governance-framework``. The committed output lives in
``outputs/`` so the PR review against FINOS is a straight file
comparison.
"""

from .render import render_all, render_mitigation

__all__ = ["render_all", "render_mitigation"]
