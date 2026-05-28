---
description: Quarter-end runbook — controller review, MAR + SR 11-7 evidence.
---

# Quarter-end

- Compile `audit_events` filtered to the quarter; sort by `event_type` to surface every `POLICY_VIOLATION` and every `APPROVAL_REQUESTED → APPROVAL_RESOLVED` pair.
- Capture the `policy.yaml` snapshot in force during the quarter (git tag).
- Export `actor_portfolio_access` — quarterly access review.
- Run the eval battery + archive the report.
- Brief the head of compliance with the four-card pass-rate from the latest eval report.
- File MAR Art. 16 suspicious-order reports if any audit row patterns match the flagged behaviours.
