---
description: Where BondFoundry is going - the milestones, the larger roadmap issues and how to take one on.
---

# Roadmap

The roadmap lives in [`ROADMAP.md`](https://github.com/esploro-group/bondfoundry/blob/main/ROADMAP.md),
in the GitHub [milestones](https://github.com/esploro-group/bondfoundry/milestones) and on the
[roadmap board](https://github.com/orgs/esploro-group/projects/1). In short:

- **0.4: a governed stack you can trust.** Authenticate callers of the governed MCP server and
  bind them to a tenant, make the FINOS mapping claim only controls that run, fix installation
  and the container images, and connect FIX orders to the policy gate.
- **0.5: curves, spreads and limits a desk can check.** Curve construction from market
  instruments, spread analytics, pre-trade investment guideline checks, policy replay against
  past audit rows, faster book-level risk, and per-tenant notification channels.
- **Later.** Callable bonds, FRNs and inflation-linked bonds priced from market data, and a
  Kubernetes deployment of the full stack.

Issues labelled
[`roadmap`](https://github.com/esploro-group/bondfoundry/issues?q=is%3Aissue+is%3Aopen+label%3Aroadmap)
are good to own end to end. Each lists design questions to settle in
[Discussions](https://github.com/esploro-group/bondfoundry/discussions/categories/ideas) before coding.
