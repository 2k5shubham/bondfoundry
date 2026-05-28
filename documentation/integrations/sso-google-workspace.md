---
description: Configuring BondFoundry OIDC against Google Workspace.
---

# SSO — Google Workspace

1. **Create OAuth credentials** in Google Cloud Console (Workspace tenant).
2. **Add the authorized redirect URI** `https://your-bondfoundry-host/auth/callback`.
3. **Note the client ID + secret.**
4. **Set env vars:**

   ```
   BONDFOUNDRY_AUTH_BACKEND=oidc
   BONDFOUNDRY_OIDC_ISSUER=https://accounts.google.com
   BONDFOUNDRY_OIDC_CLIENT_ID=<client-id>.apps.googleusercontent.com
   BONDFOUNDRY_OIDC_CLIENT_SECRET=<secret>
   BONDFOUNDRY_OIDC_REDIRECT_URI=https://your-host/auth/callback
   BONDFOUNDRY_OIDC_ACTOR_CLAIM=email
   ```

5. **Restrict to your Workspace domain** by adding the `hd` query param to the IdP redirect (planned: configurable in v0.3).
