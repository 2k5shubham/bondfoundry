---
description: BondFoundry's PRs against finos/ai-governance-framework — status, doc-status, SIG meeting log.
---

# Reference implementation submission status

BondFoundry's contributions to the [FINOS AI Governance Framework](https://github.com/finos/ai-governance-framework) follow the FINOS submission flow: DCO sign-off → PR → SIG review → `doc-status: Pre-Draft → Draft → Working-Group-Approved → Approved-Specification`.

## Proposed mitigations

| `mi-*` | Title | Mitigates | Status | PR | Notes |
|---|---|---|---|---|---|
| `mi-24` | HMAC-signed approval envelopes | AIR-SEC-24 | Pre-Draft | (not yet opened) | Implementation: `bondfoundry_policy/envelope.py`. Tests pass. |
| `mi-25` | Hash-chained tamper-evident audit log | AIR-DET-21, AIR-RC-22 | Pre-Draft | (not yet opened) | Tier-3 reference. Implementation: `bondfoundry_engine/audit/chain.py`. |
| `mi-26` | Session-aggregate materiality ledger | AIR-OP-6, AIR-OP-7 | Pre-Draft | (not yet opened) | Closes the split-trade bypass. |
| `mi-28` | MCP server allowlist + manifest pinning | AIR-SEC-26 | Pre-Draft | (not yet opened) | **Not wired:** `supply_chain.py` is unit-tested but the agent does not call it ([#2](https://github.com/esploro-group/bondfoundry/issues/2)). |
| `mi-29` | Agent-state hash chain | AIR-SEC-27 | Pre-Draft | (not yet opened) | Extends Tier-3 to the agent process. **Not wired:** the verifier exists but the agent store does not write the chain ([#2](https://github.com/esploro-group/bondfoundry/issues/2)). |
| `mi-30` | Least-privilege runtime tool allowlist | AIR-PREV-18, AIR-SEC-24 | Pre-Draft | (not yet opened) | **Not wired:** `least_privilege.py` is not called by the agent loop ([#2](https://github.com/esploro-group/bondfoundry/issues/2)). |
| `mi-31` | `framework_ref` evidence schema | AIR-DET-21 | Pre-Draft | (not yet opened) | **Proposed standard.** Cross-cutting. |
| `mi-32` | Continuous AIGF coverage gate | AIR-OP-14 | Pre-Draft | (not yet opened) | CI enforces static catalog coverage at 100%. The ≥ 85% live-eval threshold needs a running agent and is not in CI. |
| `mi-33` | Auditor evidence-pack generator | AIR-RC-22, AIR-RC-23 | Pre-Draft | (not yet opened) |  |

Mitigation files are rendered to [`packages/bondfoundry_finos/src/bondfoundry_finos/submission/outputs/`](../../packages/bondfoundry_finos/src/bondfoundry_finos/submission/outputs/) by `bondfoundry-finos submission render`. PR diff is a straight file comparison against `finos/ai-governance-framework/docs/_mitigations/`.

## SIG engagement log

| Date | Topic | Outcome |
|---|---|---|
| (TBD) | Introduce BondFoundry as proposed RI | open agenda issue with `📆 meeting` label |
| (TBD) | Review `framework_ref` evidence schema (mi-31) | propose as cross-cutting addition |
| (TBD) | Coverage gate threshold + reporting cadence | align with v2.1 roadmap |

We follow the AI Readiness SIG's bi-weekly cadence; meeting notes land in GitHub issues on `finos/ai-governance-framework`.

## DCO

Pull requests to FINOS repositories must be DCO-signed (`git commit -s`); submissions from this project will be. See [CONTRIBUTING.md](https://github.com/esploro-group/bondfoundry/blob/main/CONTRIBUTING.md).

## What happens after Approved-Specification

Once any mitigation reaches `Approved-Specification` status:

- The AIGF site lists BondFoundry in the mitigation page's "Reference implementations" section.
- The `bondfoundry-finos coverage` report tags the mitigation as `finos_approved: true` in its JSON output.
- The README badge changes color (green at ≥ 90% mitigations approved).
