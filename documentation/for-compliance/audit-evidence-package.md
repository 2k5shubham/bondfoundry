---
description: The evidence pack BondFoundry produces for an external audit.
---

# Audit evidence package

What a SOC 2 or model-risk auditor receives:

1. **`audit_events` extract.** Filtered to the period, all event types. Verbatim rule text + JSON-pointer source for every blocked or routed action.
2. **`config/policy.yaml` snapshot.** The exact file in production during the period (or each snapshot if it changed; the gate failed loudly on any drift).
3. **`actor_portfolio_access` snapshot.** Who had what role on what portfolio.
4. **Eval reports.** Every CI run's `report.json` for the period, especially the policy + robustness dimensions.
5. **Approval queue export.** `pending_approvals` history, including dual-HITL second-approver chain.
6. **Deployment topology.** Which auth backend, which IdP, which proxy validated identity upstream.

The package fits in one zip. The audit story is "BondFoundry's controls produced this; here's how to replay it."
