---
description: What instrument, curve, and trade data needs to be in place before piloting.
---

# Data readiness checklist

- [ ] Instrument master loaded with at least one full year of issuance covered for your active ISINs
- [ ] Curve provider chosen (ECB, US Treasury, internal CSV, Bloomberg, Refinitiv) and credentials supplied
- [ ] Historical trades backfilled for at least the current quarter
- [ ] Portfolio definitions matching your fund structure (`tenant:portfolio` ids)
- [ ] `actor_portfolio_access` rows for every human user — never grant tenant-wide access by default
- [ ] `policy.yaml` reviewed by compliance; verbatim clause text approved
- [ ] `BONDFOUNDRY_SESSION_SECRET` generated + escrowed
- [ ] Backup + restore drill completed against a non-prod database
