---
description: Walkthrough script for an auditor — what to demo, in what order.
---

# Walkthrough script

A 30-minute walkthrough for an external auditor.

1. **Identity.** Show `/auth/me`. Switch tenant via the workspace UI; show cross-tenant read returning 404.
2. **T0 read.** Ask the agent to price US10Y. Show the audit row.
3. **T2 HITL.** Ask the agent to book a 50M trade. Show the gate's response envelope with verbatim rule text + JSON-pointer source. Approve in the modal; show the second audit row.
4. **T3 deny.** Ask the agent to delete an instrument. Show the Deny + the `POLICY_VIOLATION` audit row.
5. **T3 dual-HITL.** As a manager, request a destructive op. Approve once; state goes `AWAIT_SECOND`. Show second-approver flow refuses same actor with 403.
6. **Audit append-only.** From psql, try `UPDATE audit_events SET tool = 'x' WHERE id = 1;` — show the trigger raising.
7. **Eval evidence.** Open `evals/results/latest/report.html`; show the policy dimension at 100%.
