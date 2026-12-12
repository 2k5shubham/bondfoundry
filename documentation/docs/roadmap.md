# Roadmap

This page summarises what is shipped, what is in flight, and what is
intentionally deferred. The full roadmap lives in
[`ROADMAP.md`](https://github.com/esploro-group/bondfoundry/blob/main/ROADMAP.md).

## What's shipped vs. planned

| Capability | Status |
|---|---|
| Policy gate (pure function plus 65 tests) | shipped |
| HMAC-signed approval envelopes | shipped |
| Session-aggregate materiality ledger | shipped |
| JWKS TTL cache with rotation | shipped |
| Session-bound OIDC state cookies | shipped |
| AIGF v2.0 risk + mitigation enums + tool catalog | shipped |
| `bondfoundry-finos` CLI (mapping, coverage, evidence-pack, submission render, badges) | shipped |
| Cross-framework refs (NIST AI RMF / NIST 800-53r5 / EU AI Act / ISO 42001 / SR 11-7 / OWASP / FFIEC / MAS) | shipped |
| FINOS submission package (9 mi-*.md files) | shipped |
| Hash-chained audit log (Tier 3) plus verifier | in progress (Phase D) |
| QuantLib pricing | in progress (Phase F) |
| FIX 4.4 OMS gateway | in progress (Phase M) |
| Bloomberg + Refinitiv curve adapters | in progress (Phase N) |
| Slack + Teams notifications | in progress (Phase O) |
| Multi-agent A2A flows | in progress (Phase P) |
| End-to-end OpenTelemetry traces | in progress (Phase Q) |
| Per-portfolio policy editor (workspace) | in progress (Phase R) |
| HA + restore drills | in progress (Phase S) |

## Out of scope (intentional)

- Managed-service / SaaS hosting. BondFoundry stays self-hosted; the
  FINOS RI status is the credibility unit.
- Live trading without adopter-side validation of the pricing math.
- Direct replacement for BlackRock Aladdin, SimCorp Dimension,
  Charles River, or Bloomberg AIM. BondFoundry is designed to sit
  alongside whatever OMS / book-of-record / risk system already runs
  the desk, not replace them.
