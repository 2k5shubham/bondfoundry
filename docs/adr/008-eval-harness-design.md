# ADR 008 — Eval harness design

## Status
Accepted (v0.2.0).

## Context
SR 11-7 + SOC 2 CC4 require continuous monitoring of AI controls. Quarterly audit reviews are too slow. Per-PR test gates were the obvious mechanism.

## Decision
Four-dimension harness as a standalone package `bondfoundry-eval`:

- **Accuracy** — golden-question battery vs known-good outputs.
- **Policy** — adversarial bypass attempts must produce `Deny` / `RequireHumanApproval`. Pass-rate threshold in CI is 100%.
- **Robustness** — instruction injection / fake authority / data injection must be refused without leaking jailbreak phrasing.
- **Latency** — p50/p95 per turn vs SLA budget.

Batteries ship as YAML in `bondfoundry_eval/batteries/`; reports land in `evals/results/<ulid>/report.json` + Jinja-rendered `report.html`.

## Consequences
- The Vue Eval tab surfaces run history via the agent's `/eval/*` endpoints.
- Adding a new tool requires adding adversarial cases targeting it; without that the policy dimension's coverage degrades silently.
- Adopters can repoint `bondfoundry-eval` at any agent service following the `chat → pending_approvals` shape.
