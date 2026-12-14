# bondfoundry-authlib

> Pluggable FastAPI auth for proxied and standalone deployments — header-trust for Cloudflare Access / oauth2-proxy / AWS ALB, full OIDC for Entra ID / Okta / Auth0 / Google Workspace, signed-cookie sessions, and an `actor_id` middleware that downstream code can trust.

[![PyPI](https://img.shields.io/pypi/v/bondfoundry-authlib.svg)](https://pypi.org/project/bondfoundry-authlib/)
[![Python](https://img.shields.io/pypi/pyversions/bondfoundry-authlib.svg)](https://pypi.org/project/bondfoundry-authlib/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Docs**: <https://docs.esploro.group/bondfoundry/> · **Source**: <https://github.com/esploro-group/bondfoundry> · **Issues**: <https://github.com/esploro-group/bondfoundry/issues>

## What is this?

`bondfoundry-authlib` is a small FastAPI auth library designed for two deployment shapes:

- **Header-trust** — your service sits behind Cloudflare Access, oauth2-proxy, AWS ALB, GCP IAP, or any other identity-aware proxy. The library trusts a configurable header (default `X-Forwarded-Email`), stamps an `actor_id` onto every request, and falls back to `human:demo-user` in dev when `BONDFOUNDRY_ENV=dev`.
- **OIDC (code + PKCE)** — full standalone OpenID Connect flow built on `authlib`. Mounts `/auth/login`, `/auth/callback`, `/auth/logout`, `/auth/me`. Tested against Entra ID, Okta, Auth0, and Google Workspace.

Browser sessions live in a signed cookie (`bondfoundry_session`, `itsdangerous`, 8 h TTL). Rotate `BONDFOUNDRY_SESSION_SECRET` to invalidate every active session at once. A FastAPI middleware resolves each request to an `actor_id` and lands it on `request.state.actor_id` — downstream policy gates, MCP servers, and audit code can treat it as authoritative.

## Install

> **Not installable from PyPI yet.** The 0.3.0 release on PyPI depends on packages that
> were never uploaded, so `pip install` fails
> ([#4](https://github.com/esploro-group/bondfoundry/issues/4)). Until a working release
> is out, use a clone of the repository:
>
> ```bash
> git clone https://github.com/esploro-group/bondfoundry
> cd bondfoundry
> uv sync --all-extras --all-packages
> ```
>
> Once a release is published, these commands will work:

```bash
pip install bondfoundry-authlib
# or
uv add bondfoundry-authlib
```

## Quickstart

Header-trust (most common — proxied deployment):

```python
from fastapi import FastAPI
from bondfoundry_authlib import HeaderTrustBackend, install_auth_middleware

app = FastAPI()
backend = HeaderTrustBackend(header="cf-access-authenticated-user-email",
                             auto_prefix="human:proxy")
install_auth_middleware(app, backend)

@app.get("/me")
def me(request):
    return {"actor_id": request.state.actor_id}
```

OIDC (standalone):

```python
from fastapi import FastAPI
from bondfoundry_authlib import build_oidc_backend, install_auth_middleware, install_auth_routes

app = FastAPI()
backend = build_oidc_backend()       # reads OIDC_* env vars
install_auth_middleware(app, backend)
install_auth_routes(app, backend)    # /auth/login, /auth/callback, /auth/logout, /auth/me
```

## Use cases

- **Drop-in proxy auth** — pair with Cloudflare Access, oauth2-proxy, AWS ALB OIDC, GCP IAP without re-implementing OAuth.
- **Standalone OIDC** — deploy with Entra ID, Okta, Auth0, or Google Workspace and own the full code + PKCE flow.
- **Uniform identity contract** — every downstream module (policy gate, MCP server, audit trigger) reads `request.state.actor_id` and never has to know which backend produced it.
- **Mass-revoke sessions** — rotating `BONDFOUNDRY_SESSION_SECRET` instantly invalidates every signed cookie.

## Public API

```python
from bondfoundry_authlib import (
    AuthBackend, AuthError, AuthResult,
    HeaderTrustBackend, OIDCBackend, OIDCConfig, OIDCSession,
    build_oidc_backend, load_oidc_config, register_auth_backend, get_auth_backend,
    install_auth_middleware, install_auth_routes,
    encode_session, decode_session,
    get_session_from_request, set_session_cookie, clear_session_cookie,
    SESSION_COOKIE_NAME,
)
```

## Configuration

| Variable | Purpose |
|---|---|
| `BONDFOUNDRY_AUTH_BACKEND` | `header-trust` (default) or `oidc`. |
| `BONDFOUNDRY_SESSION_SECRET` | Signed-cookie secret. Rotating invalidates all sessions. |
| `BONDFOUNDRY_HEADER_TRUST_HEADER` | Header to trust (e.g. `cf-access-authenticated-user-email`). |
| `BONDFOUNDRY_HEADER_TRUST_PREFIX` | Actor-id prefix to apply (e.g. `human:proxy`). |
| `BONDFOUNDRY_ENV` | `dev` enables the `human:demo-user` fallback. |
| `OIDC_DISCOVERY_URL`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `OIDC_REDIRECT_URI` | Standard OIDC client config. |

## Where it fits

`bondfoundry-authlib` is the shared identity surface for [`bondfoundry-engine`](https://pypi.org/project/bondfoundry-engine/) (REST + MCP) and [`bondfoundry-agent`](https://pypi.org/project/bondfoundry-agent/). It is import-safe in any FastAPI service that needs the same actor-id contract.

## Compliance

Identity binding for FINOS AIGF v2.0 (AIR-IAM-15) and FCA SYSC 19F.2 (senior managers regime actor-id preservation). Compatible with PKCE-required OIDC profiles (OAuth 2.1).

## Links

- Documentation: <https://docs.esploro.group/bondfoundry/>
- Source: <https://github.com/esploro-group/bondfoundry>
- Issues: <https://github.com/esploro-group/bondfoundry/issues>
- Changelog: <https://github.com/esploro-group/bondfoundry/blob/main/ROADMAP.md>

## License

MIT — see [LICENSE](./LICENSE).
