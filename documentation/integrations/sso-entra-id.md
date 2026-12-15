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

## Bind users to a tenant

BondFoundry takes a person's tenant from the identity provider, never from the client. An unknown
user is refused (403) unless their tenant comes from a verified token claim or the deployment has a
default tenant. The `X-Tenant-Id` header is only checked against that tenant; a mismatch gets 403.

- **Several tenants (funds) in one deployment.** Issue a claim that carries the BondFoundry tenant
  id, and name it:

  ```
  BONDFOUNDRY_OIDC_TENANT_CLAIM=<claim name>
  ```

  If each fund signs in through its own Entra tenant, the built-in `tid` claim works: name each
  BondFoundry tenant by that Entra tenant id. Otherwise add an optional claim from a directory
  extension attribute (for example `extension_<app-id>_bondfoundryTenant`) under
  **Token configuration**, and set the variable to that claim's name. If the claim is configured
  but missing from a token, sign-in fails with 401.
- **One tenant.** Skip the claim and set `BONDFOUNDRY_HUMAN_DEFAULT_TENANT=<tenant id>` on the
  engine. New users are created in that tenant.

Users who already have an `actors` row keep its tenant. A token whose claim names another tenant is
refused rather than moving the user. See
[ADR 004](https://github.com/esploro-group/bondfoundry/blob/main/docs/adr/004-multi-tenant-and-portfolio-acl.md).

Mapping Entra groups or app roles to portfolio roles is not built in yet
([#61](https://github.com/esploro-group/bondfoundry/issues/61)); grant roles in
`actor_portfolio_access` for now.
