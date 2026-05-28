---
description: BondFoundry integrations — what's built in and how to plug in your own.
---

# Integrations overview

| Category | Built-in | Planned |
|---|---|---|
| Identity / SSO | OIDC (Entra ID, Okta, Auth0, Google Workspace), header-trust (Cloudflare Access, oauth2-proxy, AWS ALB) | SAML via OneLogin direct |
| Market data | ECB, US Treasury, CSV | Bloomberg BVAL, Refinitiv Eikon |
| OMS / EMS | (none — call `create_trade` via REST/MCP) | FIX 4.4 gateway, generic REST adapter |
| Notifications | (none) | Slack, Microsoft Teams |
| Storage | Postgres | (no managed alternative; bring your own HA) |

**Bring your own.** See [Bring your own](bring-your-own.md) for the protocol contracts (`CurveProvider`, `AuthBackend`).
