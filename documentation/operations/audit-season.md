---
description: Audit season — what to expect, what to prepare, how BondFoundry helps.
---

# Audit season

What auditors ask for, and where BondFoundry produces it:

- **Policy document** → `config/policy.yaml` snapshot for the period.
- **List of users with access** → `actors` + `actor_portfolio_access` extract.
- **Sample of high-risk transactions** → `audit_events` where `event_type IN ('APPROVAL_REQUESTED','APPROVAL_RESOLVED')`.
- **Evidence of SoD** → audit rows for T3 ops showing distinct proposer + first-approver + second-approver.
- **Independent challenge** → `evals/results/` for the period.
- **Logical access reviews** → quarterly access extract with diffs.

The walkthrough script in [for-compliance/walkthrough-script](../for-compliance/walkthrough-script.md) is the demo runsheet.
