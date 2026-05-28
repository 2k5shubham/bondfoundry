# bondfoundry-authlib

The BondFoundry auth library — shared between the engine REST/MCP layer and the agent service.

Two pluggable backends selected by `BONDFOUNDRY_AUTH_BACKEND`:

- **`header-trust`** (default) — trusts upstream proxy headers (Cloudflare Access, oauth2-proxy, AWS ALB). Dev fallback to `human:demo-user` when `BONDFOUNDRY_ENV=dev`.
- **`oidc`** — full OIDC code+PKCE flow using `authlib`. Tested with Entra ID, Okta, Auth0, Google Workspace.

Browser sessions live in a signed cookie (`bondfoundry_session`, `itsdangerous`, 8h TTL). Rotate `BONDFOUNDRY_SESSION_SECRET` to invalidate every active session.

Mounts `/auth/login`, `/auth/callback`, `/auth/logout`, `/auth/me`. Provides the FastAPI middleware that resolves every request to an `actor_id` and lands it on `request.state.actor_id`.

See [`/documentation/integrations/`](../../documentation/integrations/) for per-IdP setup guides.
