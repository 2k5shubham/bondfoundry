---
description: Fronting BondFoundry with Cloudflare Access (header-trust backend).
---

# SSO — Cloudflare Access

Cloudflare Access fronts your application; BondFoundry trusts the headers it injects.

1. **Create a Cloudflare Access application** for your BondFoundry host.
2. **Configure the policies** (which users / groups / IdPs may reach the app).
3. **Set BondFoundry env vars:**

   ```
   BONDFOUNDRY_AUTH_BACKEND=header-trust
   BONDFOUNDRY_HEADER_TRUST_HEADER=cf-access-authenticated-user-email
   BONDFOUNDRY_HEADER_TRUST_PREFIX=human:proxy
   ```

4. **Lock down the origin.** Cloudflare's `Service Auth` header (`Cf-Access-Client-Id` / `Cf-Access-Client-Secret`) should restrict origin requests to Cloudflare's IPs only. If anyone can reach BondFoundry directly with a forged header, you have no auth at all.

Resulting actor id: `human:proxy:<email>`.
