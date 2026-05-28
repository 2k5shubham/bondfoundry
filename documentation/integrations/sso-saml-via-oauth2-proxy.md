---
description: Using oauth2-proxy to bridge SAML IdPs into BondFoundry's header-trust backend.
---

# SSO — SAML via oauth2-proxy

BondFoundry doesn't speak SAML natively. The pragmatic bridge: deploy `oauth2-proxy` in front of BondFoundry; oauth2-proxy handles SAML/OIDC and injects `X-Auth-Request-Email`.

```
BONDFOUNDRY_AUTH_BACKEND=header-trust
BONDFOUNDRY_HEADER_TRUST_HEADER=x-auth-request-email
BONDFOUNDRY_HEADER_TRUST_PREFIX=human:sso
```

Configure oauth2-proxy to require login + forward the `X-Auth-Request-Email` header. Restrict the BondFoundry origin to traffic coming from oauth2-proxy (e.g. via network policy or shared secret).

Resulting actor id: `human:sso:<email>`.
