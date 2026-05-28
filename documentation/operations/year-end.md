---
description: Year-end runbook — audit prep, evidence pack assembly, key rotation.
---

# Year-end

- **Audit prep.** Bundle the SOC 2 Type 2 evidence pack. See [for-compliance/type-2-evidence-package](../for-compliance/type-2-evidence-package.md).
- **Key rotation.** Rotate `BONDFOUNDRY_SESSION_SECRET` (logs everyone out — communicate in advance). Rotate OIDC client secret.
- **Backup retention.** Move out-of-period audit log partitions to cold storage; verify restore path.
- **Policy review.** Each clause's `rule_text` reviewed by compliance; the gate's verbatim citation must still be accurate.
- **Disaster recovery drill.** Restore from backup in a non-prod environment; verify the audit log triggers still fire.
