---
description: Slack notifications for HITL approvals — shipped in v0.3.0.
---

# Slack

**Status: shipped (v0.3.0).** Outbound webhook dispatcher for
governance-relevant audit events, packaged separately as
`bondfoundry-notifications` so adopters with strict data-egress rules
can opt out cleanly.

## Events

| Event | Rendered as |
|---|---|
| `APPROVAL_REQUESTED` | Amber Block Kit card with deep-link to the approvals modal |
| `T3_SECOND_APPROVAL` | Amber card flagging dual-HITL needs the second manager |
| `POLICY_VIOLATION` | Red card with denied clause + audit row id |
| `RATE_LIMIT_EXCEEDED` | Red card with actor + tool + retry-after |
| `PROMPT_INJECTION_SUSPECTED` | Violet card with pattern + sanitised excerpt |
| `CREDENTIAL_SCRUB` | Violet card noting what was redacted |
| `SCHEMA_VIOLATION` | Violet card with the offending tag/field |

## Setup

1. Create a Slack incoming webhook URL.
2. Generate an encryption key for at-rest webhook storage:

    ```bash
    export BONDFOUNDRY_NOTIFICATIONS_KEY=$(openssl rand -base64 32)
    ```

3. Configure the channel (env-based loader; production deployments use the
   `notification_channels` table):

    ```bash
    export BONDFOUNDRY_NOTIFICATIONS_CONFIG='{
      "channels": [
        {
          "tenant_id": "demo",
          "channel_type": "slack",
          "webhook_url": "https://hooks.slack.com/services/T.../B.../...",
          "event_types": ["APPROVAL_REQUESTED", "POLICY_VIOLATION"],
          "include_payload": false
        }
      ]
    }'
    ```

4. Run the dispatcher:

    ```bash
    bondfoundry-notifications
    # or: docker compose up notifications
    ```

## Deep-link template

The button on each Block Kit card opens
`{BONDFOUNDRY_WORKSPACE_URL}/approvals/{approval_id}` directly in the
workspace UI.

## PII guard

`request_payload` is excluded by default. Set
`BONDFOUNDRY_NOTIFICATIONS_INCLUDE_PAYLOAD=true` (per-channel
`include_payload: true` overrides this) to include the raw payload.
Keep it off in production unless your Slack workspace has the same
retention controls as your audit DB — Slack history is a separate
data-residency surface.

## FINOS AIGF coverage

| Risk | How Slack helps |
|---|---|
| AIR-OP-18 (HITL) | First-class notification for every approval queue entry |
| AIR-DET-21 (decision audit) | Each card carries the audit row id for join-back |
| AIR-OP-17 (rationale + citation) | Approver opens the workspace via deep link to add rationale |
