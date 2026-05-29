# Roadmap

BondFoundry v0.3.0 is feature-complete on both axes — the buy-side desk
surface and the FINOS AIGF v2.0 reference implementation. This roadmap
tracks what's shipped, what's in flight, and what's intentionally
deferred to v0.4 / v1.0.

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
- FIX 4.4 acceptor + `ExecutionReport` flowback (`PendingNew` on HITL, `Filled` on approval)
- Per-portfolio policy editor in the workspace (manager-only, dual-HITL diff approval, append-only `policy_overrides_history`)
- Multi-agent A2A — credit risk analyst, treasury ops, MNPI compliance reviewer personas; in-tenant message bus with audit
- Slack + Teams notification dispatcher (Block Kit + Adaptive Card, per-tenant routing, encrypted webhook URLs)

### FINOS AIGF v2.0 reference implementation

- 23 / 23 risks mapped, 6 / 6 v2.0 agentic mitigations implemented
- `framework_ref` evidence schema on every audit row and eval case (proposed as `mi-31`)
- Cross-framework refs: NIST AI RMF, NIST AI 600-1, NIST SP 800-53r5, EU AI Act, ISO/IEC 42001, SR 11-7, FFIEC IT Handbook, OWASP LLM Top-10 2025, OWASP ML Top-10 2023, MAS FEAT, MAS Veritas, SEC Rule 17a-4
- 9 `mi-*.md` submission files rendered + ready to PR against `finos/ai-governance-framework`
- AIGF coverage CI gate at ≥ 85% live-eval; static catalog coverage at 100%
- 161 eval cases across accuracy / policy / robustness / latency batteries, each tagged with `framework_ref`

### Operational

- Tier-3 hash-chained audit log + agent-side state-integrity chain
- HMAC-signed approval envelopes (closes the LLM spoof path on AIR-SEC-24)
- Session-aggregate materiality ledger (closes the split-trade bypass)
- Prompt-injection firewall (8 patterns, 4 modes), PII redaction, credential scrubber, JSON Schema validation per MCP tool
- MCP supply-chain allowlist + manifest sha256 pinning
- End-to-end OpenTelemetry tracing across engine, MCP, agent, FIX, notifications, fastworker — single `trace_id` joins to audit `correlation_id`
- Postgres HA runbook (Patroni template); fastworker control-plane leader election via Postgres advisory lock
- Age-encrypted backups + `bondfoundry-finos verify-restore` drill

## v0.4 — In flight 🚧

- **FINOS AI Readiness SIG submission.** Open the 9 mitigation PRs against `finos/ai-governance-framework`, DCO sign-off, progress doc-status Pre-Draft → Draft → Working-Group-Approved → Approved-Specification. Playbook: [`documentation/for-finos/how-to-submit.md`](documentation/for-finos/how-to-submit.md).
- **QuantLib parity-gating.** Lock callables / FRNs / inflation-linked against published reference bonds before flipping them to "fully parity-tested."
- **Multi-replica A2A fanout.** Cross-replica message delivery via Postgres `LISTEN/NOTIFY` (single-replica router shipped; multi-replica is next).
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
