---
description: How to bring your own integration — curve providers, auth backends, OMS adapters.
---

# Bring your own

Three extension surfaces:

- **Curve providers.** Implement the `CurveProvider` protocol in `integrations/curve_providers.py`; register in the providers dict.
- **Auth backends.** Subclass `AuthBackend` in `bondfoundry_authlib.backend`; call `register_auth_backend("mybackend", instance)`. Set `BONDFOUNDRY_AUTH_BACKEND=mybackend`.
- **OMS adapters.** Wire a new T2 tool that fronts your OMS. Use `create_trade`'s shape as the template; the gate handles routing.

Custom integrations live downstream of the engine package; you don't fork BondFoundry to add them. Open a PR if your integration is generic enough for upstream.
