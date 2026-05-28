---
description: Migration notes for teams moving from Bloomberg AIM.
---

# Moving from Bloomberg AIM

Bloomberg AIM bundles trade entry, compliance pre-trade checks, and post-trade processing. BondFoundry's analog:

- AIM's compliance pre-trade rules → BondFoundry's policy gate (T2 + T3 with portfolio overrides).
- AIM's audit log → `audit_events` table (append-only).
- AIM's TOMS feed → wire your OMS into BondFoundry's `create_trade` tool with HITL.

Map your AIM Rule IDs to `PolicyReason` enum entries; the gate's verbatim rule text replaces AIM's rule descriptions in the audit trail.
