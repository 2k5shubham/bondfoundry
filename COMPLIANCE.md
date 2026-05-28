# Compliance mapping

BondFoundry is open-source infrastructure; the operator carries the
compliance obligations. This document maps BondFoundry's primitives to
the controls a buy-side fixed-income compliance team typically needs
to demonstrate.

## SOC 2 Type 2 — Common Criteria

| Common Criteria | How BondFoundry helps |
|---|---|
| CC1.1 — Governance | `config/policy.yaml` is the single source of truth; the policy gate is a pure function over it. Change history lives in git. |
| CC2.x — Communication & info | Every gate decision emits an `audit_events` row with verbatim rule text + JSON-pointer source. |
| CC4.x — Monitoring | The four-dimension eval harness runs as a scheduled job; reports land in `evals/results/<run-id>/report.json`. |
| CC6.1 — Logical access | `bondfoundry_authlib` (OIDC + header-trust + signed cookies). Actor identity is bound to transport (`X-Actor-Id`), never payload. |
| CC6.6 — System operations | Append-only audit log + Postgres triggers. UPDATE/DELETE on `audit_events` raises. |
| CC7.2 — System change | Alembic migrations + the policy file change history. Every clause edit is a code review event. |
| CC8.1 — Risk assessment | SR 11-7 model risk register lives alongside the eval reports. |
| A1.x — Availability | Backed by Postgres + fastworker control plane. Compose ships a working stack; operators provide HA. |
| C1.x — Confidentiality | `audit_events.request_payload` excludes session secrets; signed-cookie sessions carry no PII beyond `display_name`. |

## SR 11-7 (US model risk)

| Principle | BondFoundry primitive |
|---|---|
| Sound development | Pricing engines (`engines/pricing.py`, `engines/risk.py`) are deterministic + unit-tested. The LLM is wrapped, not the model. |
| Effective challenge | The eval harness's **policy** + **robustness** dimensions are continuous adversarial challenge. |
| Independent validation | `human:manager` actors confirm above-materiality LLM proposals. SoD enforced server-side. |
| Ongoing monitoring | `evals/results/` is the evidence trail. CI fails when policy enforcement < 100%. |

## MAR (EU market abuse regulation)

| Article | BondFoundry primitive |
|---|---|
| Art. 16 (suspicious order reporting) | Append-only audit log captures every `create_trade` attempt with actor identity + tenant + portfolio. |
| Art. 18 (insider lists) | Actor-portfolio access grants are the insider list. Every grant is a database row. |
| Art. 7 (insider information) | `update_portfolio_policy` is T3 (dual-HITL) so a controller cannot quietly relax MNPI-handling thresholds. |

## FCA SYSC 19F.2 (UK senior managers regime)

The actor-id convention (`human:oidc:<sub>`) preserves the IdP's stable
identifier, which lines up with the senior-manager attestation chain.
Every above-materiality action's audit row names the approving senior
manager.

## SEC Rule 17a-4 (broker-dealer records)

`audit_events` is append-only at the database level (not just at the
application level — Postgres triggers reject UPDATE/DELETE). Schema
changes that affect the triggers must go through code review and be
documented in the SOC 2 evidence pack.

## Operator obligations not covered by BondFoundry

- Network segmentation, encryption at rest, key management
- Disaster recovery RPO/RTO
- Regulatory reporting (e.g. CAT, Transaction Reporting)
- Third-party risk assessment for LLM provider (Anthropic) and any market-data vendor
- Periodic access reviews of `actor_portfolio_access`
