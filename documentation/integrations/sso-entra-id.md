---
description: Configuring BondFoundry OIDC against Microsoft Entra ID (Azure AD).
---

# SSO — Microsoft Entra ID

1. **Register an app** in Entra ID. Note the application (client) ID and tenant ID.
2. **Add a redirect URI** `https://your-bondfoundry-host/auth/callback`.
3. **Create a client secret**. Copy it immediately — Entra won't show it again.
4. **Set API permissions** to include `openid`, `profile`, `email`.
5. **Set BondFoundry env vars:**

   ```
   BONDFOUNDRY_AUTH_BACKEND=oidc
   BONDFOUNDRY_OIDC_ISSUER=https://login.microsoftonline.com/<tenant>/v2.0
   BONDFOUNDRY_OIDC_CLIENT_ID=<application-id>
   BONDFOUNDRY_OIDC_CLIENT_SECRET=<secret>
   BONDFOUNDRY_OIDC_REDIRECT_URI=https://your-host/auth/callback
   BONDFOUNDRY_OIDC_ACTOR_CLAIM=upn   # or "sub", "email", "preferred_username"
   ```

6. **Restart** the agent service. Visit `/`, get redirected to login.microsoftonline.com, return signed in.

`actor_id` becomes `human:oidc:<upn>` (e.g. `human:oidc:alice@yourcompany.com`).
