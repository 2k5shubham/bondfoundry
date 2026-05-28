# bondfoundry-notifications

Outbound notifications for governance-relevant audit events: HITL
requests, policy violations, dual-approval second steps, rate-limit
breaches, suspected prompt injection.

Why a separate package: adopters with strict data-egress rules
(life sciences, defence, certain banks) cannot route trade-adjacent
events through Slack or Teams at all. Making notifications opt-in
keeps the engine package free of webhook dependencies and lets
compliance approve / forbid each tenant individually.

## What it sends

| Event type | Trigger |
|---|---|
| `APPROVAL_REQUESTED` | Engine creates a `pending_approvals` row |
| `POLICY_VIOLATION` | Gate denied an action (configurable severity) |
| `T3_SECOND_APPROVAL` | Dual-HITL waiting for the second manager |
| `RATE_LIMIT_EXCEEDED` | Per-actor or per-tenant cap hit |
| `PROMPT_INJECTION_SUSPECTED` | Prompt firewall flagged a request |

Per-tenant routing is held in `notification_channels(tenant_id, channel_type, webhook_url_encrypted, event_types[])`.
URL secrets are encrypted at rest with `BONDFOUNDRY_NOTIFICATIONS_KEY`.

## PII guard

By default the notification body excludes the raw `request_payload`
field. Set `BONDFOUNDRY_NOTIFICATIONS_INCLUDE_PAYLOAD=true` to include
it (off by default to avoid leaking MNPI into Slack history).

## Running

```bash
DATABASE_URL=postgresql://... \
BONDFOUNDRY_NOTIFICATIONS_KEY=$(openssl rand -base64 32) \
uv run bondfoundry-notifications
```
