---
description: Microsoft Teams notifications for HITL approvals — shipped in v0.3.0.
---

# Microsoft Teams

**Status: shipped (v0.3.0).** Mirrors the Slack integration and is
served by the same `bondfoundry-notifications` dispatcher.

## Adaptive Card format

Each event renders as a Microsoft Adaptive Card 1.4 with:

- `TextBlock` title carrying the event kind + tool + tenant
- `TextBlock` summary
- `FactSet` with tenant, actor, tool, portfolio, notional, approval id, AIGF risks
- Optional `Action.OpenUrl` button for the workspace deep link

Severity drives the card style — `attention` (red) for violations,
`warning` (amber) for approvals, `default` for informational entries.

## Setup

1. Create an incoming webhook in Teams (channel → Connectors → Incoming Webhook).
2. Same `BONDFOUNDRY_NOTIFICATIONS_KEY` as Slack (the dispatcher handles both).
3. Add a Teams entry to `BONDFOUNDRY_NOTIFICATIONS_CONFIG`:

    ```json
    {
      "tenant_id": "demo",
      "channel_type": "teams",
      "webhook_url": "https://yourtenant.webhook.office.com/webhookb2/...",
      "event_types": ["APPROVAL_REQUESTED", "T3_SECOND_APPROVAL", "POLICY_VIOLATION"],
      "include_payload": false
    }
    ```

4. Run `bondfoundry-notifications` — Slack and Teams fan out in parallel.

## Deep link

`{BONDFOUNDRY_WORKSPACE_URL}/approvals/{approval_id}` opens the
approvals modal directly from the card's "Open in workspace" button.

## PII guard

Same default as Slack: payloads are redacted unless
`BONDFOUNDRY_NOTIFICATIONS_INCLUDE_PAYLOAD=true` or the per-channel
override flag is set. Teams retention policies vary by tenant — treat
the channel as third-party storage when deciding what to surface.

## FINOS AIGF coverage

Identical control surface to Slack — see
[Slack](slack.md#finos-aigf-coverage). The same audit-row → notification
mapping applies regardless of destination protocol.
