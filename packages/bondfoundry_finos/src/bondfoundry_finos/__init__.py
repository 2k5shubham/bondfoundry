"""FINOS AI Governance Framework v2.0 tooling for BondFoundry.

Five commands wrap the AIGF v2.0 evidence story:

- ``mapping``       — emit the canonical risk → control table
- ``coverage``      — compute coverage from a battery + the catalog
- ``evidence-pack`` — bundle audit + policy + eval + control mapping
- ``verify-chain``  — verify the Tier-3 hash chain on audit_events
- ``submission``    — render mi-*.md files for FINOS PRs
- ``badges``        — emit SVG coverage badges for README + docs
- ``cross-framework`` — print the NIST / EU AI Act / ISO 42001 / SR 11-7 / OWASP cross-refs
"""

from .cross_framework import CROSS_FRAMEWORK_REFS, enrich_framework_ref
from .mapping import build_mapping_table

__all__ = ["CROSS_FRAMEWORK_REFS", "build_mapping_table", "enrich_framework_ref"]
