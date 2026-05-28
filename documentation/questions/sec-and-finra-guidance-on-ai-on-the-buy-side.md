---
description: How SEC and FINRA guidance applies to AI agents on a buy-side fixed-income desk.
---

# How does SEC + FINRA guidance apply to AI on the buy-side?

The relevant frames:

- **SEC Rule 17a-4** (broker-dealer recordkeeping). BondFoundry's `audit_events` is append-only at the database level — Postgres triggers reject `UPDATE` and `DELETE`. Schema changes that affect the triggers must be reviewed.
- **FINRA Reg Notice 24-09** (AI compliance expectations). Document supervisory procedures; the policy gate + audit log are the artifacts.
- **SR 11-7** (US model risk). Independent challenge via the eval harness; senior-manager confirmation via dual-HITL for destructive ops.
- **Form ADV Part 2A** (investment adviser disclosures). Disclose the use of AI agents in pricing/risk/order management; reference the governance controls.

The walkthrough script in [for-compliance/walkthrough-script](../for-compliance/walkthrough-script.md) covers the same ground for an external examiner.
