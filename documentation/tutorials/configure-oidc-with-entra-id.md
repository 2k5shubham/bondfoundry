---
description: End-to-end tutorial — wire BondFoundry's OIDC backend to Microsoft Entra ID.
---

# Configure OIDC with Entra ID

See [`integrations/sso-entra-id`](../integrations/sso-entra-id.md) for the env-var reference. End-to-end:

1. **Entra ID side.** Register an app; set redirect URI to `https://your-host/auth/callback`; create a client secret; grant `openid profile email` API permissions.
2. **`.env` side.**

   ```
   BONDFOUNDRY_AUTH_BACKEND=oidc
   BONDFOUNDRY_OIDC_ISSUER=https://login.microsoftonline.com/<tenant-id>/v2.0
   BONDFOUNDRY_OIDC_CLIENT_ID=<application-id>
   BONDFOUNDRY_OIDC_CLIENT_SECRET=<secret>
   BONDFOUNDRY_OIDC_REDIRECT_URI=https://your-host/auth/callback
   BONDFOUNDRY_OIDC_ACTOR_CLAIM=upn
   ```

3. **Restart** the agent + engine containers.
4. **Verify.** Visit `https://your-host/`; you should redirect to `login.microsoftonline.com`. Sign in. Land back on the workspace with a `bondfoundry_session` cookie.
5. **Check identity.** `/auth/me` returns `{"actor_id": "human:oidc:<upn>", "backend": "oidc"}`.

Now create `actors` rows with role grants matching your senior-manager attestation list.
