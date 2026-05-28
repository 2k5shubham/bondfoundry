---
description: Semver, deprecation policy, and how breaking changes are communicated.
---

# Versioning and deprecation

- **Semver** at the package level. Each package in `packages/` carries its own version. The agent + engine pair share a major version.
- **Alpha policy (current).** Breaking changes can land in any minor; we call them out in the changelog. Operators should pin exact versions.
- **Post-v1.0 policy.** Breaking changes only in major versions, with at least one minor of warning + deprecation shim where feasible. The policy clause names + audit row schema are stability-critical and will get a longer deprecation window (two majors).
- **Database migrations.** Every schema change ships as an Alembic migration in the engine package. Downgrade paths are provided for the previous minor only.
- **Policy file.** `policy.yaml` is operator-edited; we add fields rather than renaming. Renames go through one minor of dual-key support before the old key drops.
