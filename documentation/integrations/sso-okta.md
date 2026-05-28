---
description: Configuring BondFoundry OIDC against Okta.
---

# SSO — Okta

1. **Create an OIDC web application** in your Okta admin console.
2. **Add the redirect URI** `https://your-bondfoundry-host/auth/callback`.
3. **Note the client ID + secret + org URL.**
4. **Set env vars:**

   ```
   BONDFOUNDRY_AUTH_BACKEND=oidc
   BONDFOUNDRY_OIDC_ISSUER=https://<org>.okta.com/oauth2/default
   BONDFOUNDRY_OIDC_CLIENT_ID=<client-id>
   BONDFOUNDRY_OIDC_CLIENT_SECRET=<secret>
   BONDFOUNDRY_OIDC_REDIRECT_URI=https://your-host/auth/callback
   BONDFOUNDRY_OIDC_ACTOR_CLAIM=email
   ```

5. **Restart** the agent.

For Okta-managed users + groups, you can layer group-based role grants on top: read Okta groups during the callback and use them to populate `actor_portfolio_access` rows.
