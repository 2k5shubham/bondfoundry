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

## Bind users to a tenant

BondFoundry takes a person's tenant from the identity provider, never from the client. An unknown
user is refused (403) unless their tenant comes from a verified token claim or the deployment has a
default tenant. The `X-Tenant-Id` header is only checked against that tenant; a mismatch gets 403.

- **Several tenants (funds) in one deployment.** Add a custom claim to the ID token in your
  authorization server (**Security → API → Authorization Servers → default → Claims**), for example
  `bondfoundry_tenant`, with a value expression such as `user.bondfoundryTenant` from a custom
  profile attribute. Its value must be the BondFoundry tenant id. Then set:

  ```
  BONDFOUNDRY_OIDC_TENANT_CLAIM=bondfoundry_tenant
  ```

  If the claim is configured but missing from a token, sign-in fails with 401.
- **One tenant.** Skip the claim and set `BONDFOUNDRY_HUMAN_DEFAULT_TENANT=<tenant id>` on the
  engine. New users are created in that tenant.

Users who already have an `actors` row keep its tenant. A token whose claim names another tenant is
refused rather than moving the user. See
[ADR 004](https://github.com/esploro-group/bondfoundry/blob/main/docs/adr/004-multi-tenant-and-portfolio-acl.md).

Mapping Okta groups to portfolio roles is not built in yet
([#61](https://github.com/esploro-group/bondfoundry/issues/61)); grant roles in
`actor_portfolio_access` for now.
