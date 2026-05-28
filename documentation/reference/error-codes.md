---
description: Common error responses from BondFoundry services.
---

# Error codes

## Engine REST

| Code | Meaning |
|---|---|
| 401 | Not authenticated (no session, no bearer, no header in prod) |
| 403 | Cross-tenant access, or insufficient role for portfolio |
| 404 | Resource not found (also returned for cross-tenant misses) |
| 422 | Pydantic validation error on request body |

## Engine MCP

| Result shape | Meaning |
|---|---|
| `{requires_human_approval: true, ...}` | Gate routed to HITL; tool did not execute |
| Tool error with policy_violation payload | Gate denied; audit row written |
| Tool error with non-policy reason | Application error (e.g. instrument not found) |

## Agent service

| Code | Meaning |
|---|---|
| 401 | Unauthenticated to the agent |
| 403 | Cross-tenant approval, dual-HITL same-approver, or insufficient role |
| 404 | Unknown session id or approval id |
| 409 | Approval already resolved |
