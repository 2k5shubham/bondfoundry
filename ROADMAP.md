# Roadmap

BondFoundry v0.3.0 is alpha software. This roadmap tracks what's shipped,
what's in flight, and what's deferred to v0.4 / v1.0. Some items below
exist as library code that the servers do not call yet; they are marked
as such, and the open issues on the
[roadmap board](https://github.com/orgs/esploro-group/projects/1) track the gaps.

## Status legend

- ✅ shipped
- 🚧 in flight
- 📅 planned

## v0.3.0 — Dual-positioned cut ✅

### Buy-side desk surface

- QuantLib pricing backend — ACT/ACT (ISDA / AFB / ICMA), SIFMA / TARGET2 / JPX / Bank of England calendars, Brent YTM solver (vanilla; callables / FRNs / inflation-linked scaffolded)
- Curve providers — ECB, US Treasury H.15, Bloomberg BVAL (HAPI + blpapi),
  Refinitiv (LSEG) RDP, internal CSV cube
- FX conversion for cross-currency materiality (USD / EUR / GBP / JPY / CHF)
- FIX 4.4 acceptor + `ExecutionReport` flowback (`PendingNew` on HITL, `Filled` on approval). The order router does not reach the governed server's `create_trade` yet (#6)
- Per-portfolio policy editor in the workspace (manager-only, dual-HITL diff approval, append-only `policy_overrides_history`)
- Multi-agent A2A — credit risk analyst, treasury ops, MNPI compliance reviewer personas; in-tenant message bus with audit. Library code; the agent service does not mount the A2A router yet (#2)
- Slack + Teams notification dispatcher (Block Kit + Adaptive Card, per-tenant routing, encrypted webhook URLs)

### FINOS AIGF v2.0 mapping

- 23 / 23 risks and 6 / 6 v2.0 agentic mitigations have a mapping row. Each row has a status; 6 of 29 are fully wired, and of the six agentic mitigations only AIR-DET-21 is ([mapping](documentation/for-finos/aigf-mapping.md), #2)
- `framework_ref` evidence schema on every audit row and eval case (proposed as `mi-31`)
- Cross-framework refs: NIST AI RMF, NIST AI 600-1, NIST SP 800-53r5, EU AI Act, ISO/IEC 42001, SR 11-7, FFIEC IT Handbook, OWASP LLM Top-10 2025, OWASP ML Top-10 2023, MAS FEAT, MAS Veritas, SEC Rule 17a-4
- 9 draft `mi-*.md` submission files rendered; none submitted
- Static catalog coverage gate at 100% in CI. The live-eval coverage check (≥ 85%) needs a running agent and is not in CI
- 161 eval cases across accuracy / policy / robustness / latency batteries, each tagged with `framework_ref`

### Operational

- Tier-3 hash-chained audit log (the agent-side state-integrity verifier exists, but the agent store does not write the chain yet; see #2)
- HMAC-signed approval envelopes (closes the LLM spoof path on AIR-SEC-24)
- Session-aggregate materiality ledger (closes the split-trade bypass)
- Library code, unit-tested but not yet called by the servers (#2): prompt-injection firewall (8 patterns, 4 modes), PII redaction, credential scrubber, JSON Schema validation per MCP tool, MCP supply-chain allowlist + manifest sha256 pinning
- End-to-end OpenTelemetry tracing across engine, MCP, agent, FIX, notifications, fastworker — single `trace_id` joins to audit `correlation_id`
- Postgres HA runbook (Patroni template); fastworker control-plane leader election via Postgres advisory lock
- Age-encrypted backups + `bondfoundry-finos verify-restore` drill

## v0.4 — In flight 🚧

- **FINOS AI Readiness SIG submission.** Once the controls they describe are wired in (#2), open the mitigation PRs against `finos/ai-governance-framework`, DCO sign-off, progress doc-status Pre-Draft → Draft → Working-Group-Approved → Approved-Specification. Playbook: [`documentation/for-finos/how-to-submit.md`](documentation/for-finos/how-to-submit.md).
- **QuantLib parity-gating.** Lock callables / FRNs / inflation-linked against published reference bonds before flipping them to "fully parity-tested."
- **Multi-replica A2A fanout.** Cross-replica message delivery via Postgres `LISTEN/NOTIFY` (the single-replica router exists but the agent service does not mount it yet, #2).
- **Notifications: DB-backed loader.** `notification_channels(tenant_id, channel_type, webhook_url_encrypted, event_types[])` table replacing the env-based loader.
- **Live market-data smoke tests.** Bloomberg `blpapi` + Refinitiv RDP live integration tests in a credentialled CI lane (fixture replay covers PR CI today).
- **Authlib → joserfc.** Migrate off the deprecated `authlib.jose` JWT path.

## v1.0 — Planned 📅

- **SOC 2 Type 2 evidence pack.** Continuous controls monitoring driven by the eval harness, PBC list + walkthrough script for an external auditor, reference deployment topology with documented trust boundaries.
- **Production deployment kit.** Helm chart, Terraform module for AWS / GCP / Azure, Patroni + PgBouncer compose for self-managed Postgres HA.
- **Backtesting harness.** Replay any audit-log day through a fresh policy snapshot for a counterfactual decision diff (drives AIR-DET-21 Tier-3 replay verifier).

## Out of scope (intentional)

- Managed-service / SaaS hosting. BondFoundry stays self-hosted; the FINOS RI status is the credibility unit.
- Live trading without adopter-side validation of the pricing math.
- Direct replacement for BlackRock Aladdin, SimCorp Dimension, Charles River, or Bloomberg AIM. BondFoundry is designed to sit alongside whatever OMS / book-of-record / risk system already runs the desk, not replace them.
