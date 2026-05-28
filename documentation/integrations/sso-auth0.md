---
description: Configuring BondFoundry OIDC against Auth0.
---

# SSO — Auth0

1. **Create a regular web application** in the Auth0 dashboard.
2. **Allowed callback URLs:** `https://your-bondfoundry-host/auth/callback`.
3. **Note the domain, client ID, client secret.**
4. **Set env vars:**

   ```
   BONDFOUNDRY_AUTH_BACKEND=oidc
   BONDFOUNDRY_OIDC_ISSUER=https://<tenant>.auth0.com/
   BONDFOUNDRY_OIDC_CLIENT_ID=<client-id>
   BONDFOUNDRY_OIDC_CLIENT_SECRET=<secret>
   BONDFOUNDRY_OIDC_REDIRECT_URI=https://your-host/auth/callback
   ```

5. For database-backed users, ensure your rules forward the `email` claim. For social logins, set `BONDFOUNDRY_OIDC_ACTOR_CLAIM=sub` to use Auth0's stable subject identifier.
