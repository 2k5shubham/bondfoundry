# The four pillars

BondFoundry's governance fabric rests on four primitives. Each maps
to one or more FINOS AIGF v2.0 risks and mitigations.

| Pillar | What it is | Where it lives | FINOS AIGF v2.0 ID |
|---|---|---|---|
| **Policy gate** | Single pure function every governed action passes through. Tier-routed by reversibility (T0/T1/T2/T3). Verbatim rule citation on every blocked decision. | `packages/bondfoundry_policy/` | `AIR-OP-6` Tier routing, `AIR-OP-4` SoD |
| **Hash-chained audit log** | Append-only at the DB layer (Postgres triggers reject UPDATE/DELETE) plus a sha256 chain across rows (Tier 3 tamper-evidence). | `packages/bondfoundry_engine/.../audit/chain.py` | `AIR-DET-21` Tier 3, `AIR-RC-22` |
| **HITL approval envelopes** | HMAC-signed envelopes the agent cannot forge. Single-HITL (T2) plus dual-HITL (T3). SoD enforced server-side. | `packages/bondfoundry_policy/envelope.py` | `AIR-SEC-24`, `AIR-OP-18` |
| **AIGF coverage gate** | Continuous monitoring as CI: every PR runs the eval harness and fails the build if AIGF coverage drops below 85% or any risk has zero passing cases. | `packages/bondfoundry_eval/.../coverage.py` | `AIR-OP-14` |

## Policy gate

Every governed action — every MCP tool call, every REST mutation — is
evaluated against a pure function in `bondfoundry_policy`. The gate
returns `Allow`, `RequireHumanApproval`, or `Deny`. Tier routing is
driven by the action's reversibility, not the actor's role.

## Hash-chained audit log

`audit_events` is append-only at the DB layer — Postgres triggers
reject UPDATE and DELETE. A sha256 chain runs across rows so any
tampering is detectable on replay.

## HITL approval envelopes

Approvals travel as HMAC-signed envelopes. The LLM cannot forge an
envelope because it never holds the signing key. T2 actions need a
single HITL approval; T3 actions need dual HITL with SoD enforced
server-side.

## AIGF coverage gate

The eval harness runs on every PR. Coverage below 85%, or any AIGF
risk with zero passing cases, fails the build.
