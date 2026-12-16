# Security policy

BondFoundry is alpha software and has not been pen-tested against a
production-grade adversary. We disclose known constraints openly so
adopters can decide what's safe for their environment.

## Reporting a vulnerability

Email `hello@esploro.group` (or open a GitHub security advisory in
this repo). Please include:

- Affected component (`bondfoundry_engine`, `bondfoundry_agent`, `bondfoundry_policy`, `bondfoundry_authlib`, `web`)
- Reproduction steps + expected vs actual behaviour
- Proof of concept where possible
- Disclosure window you'd like us to honour (we default to 90 days from acknowledgement)

We respond within 3 business days. Critical findings (RCE, auth bypass,
audit-log tampering) trigger an emergency release; everything else
ships in the next regular minor.

## Supported versions

Only the latest minor receives security fixes during alpha. Once we
cut v1.0 we'll support the latest two minors per the [versioning
policy](documentation/about/versioning-and-deprecation.md).

## Trust boundary — read this before deploying

Two deployment topologies are supported. Picking the wrong one is a
critical misconfiguration:

| `BONDFOUNDRY_AUTH_BACKEND` | Required topology | Failure mode |
|---|---|---|
| `header-trust` (default) | The agent + engine REST MUST be behind a reverse proxy that validates the upstream IdP and injects `X-Actor-Id`. The proxy is the trust boundary. | If exposed to the open internet, anyone can set `X-Actor-Id` and there is no authentication at all. |
| `oidc` | The agent terminates OIDC directly. `BONDFOUNDRY_OIDC_*` must be set; JWKS verification happens on every Bearer-token request. | Token validation failures fail closed (401). |

### Tenant binding for people

The engine REST API never lets a client choose a person's tenant. A
`human:*` actor's tenant comes from its existing `actors` row, from the
verified OIDC claim named by `BONDFOUNDRY_OIDC_TENANT_CLAIM`, or from
`BONDFOUNDRY_HUMAN_DEFAULT_TENANT` when an operator sets it for a
single-tenant deployment. An unknown person with none of these gets 403
and no row is created. `X-Tenant-Id` is only checked against the
resolved tenant; a mismatch gets 403. With `header-trust`, the proxy
cannot assert a tenant, so new people need the default tenant or an
`actors` row created by an operator. See ADR 004.

The engine MCP at `:8001` is intended for server-to-server use from
the agent service only. Do not expose it to the internet without an
authenticating proxy.

## Audit log integrity

`audit_events` carries `BEFORE UPDATE` / `BEFORE DELETE` triggers that
raise. Once written, rows cannot be modified by application code.
Schema changes that drop or rewrite these triggers must be flagged in
review and recorded as a control change in the SOC 2 evidence pack.

## Known limitations (alpha)

- No rate limit on `/chat/stream` — a long-running session can consume worker capacity. We recommend pairing the agent with a reverse-proxy rate limiter.
- The fastworker control plane has no built-in auth; only expose its TCP port inside the cluster.
- The Vue UI is bundled with the agent in single-container deployments; serve from a different origin in zero-trust deployments and set CORS explicitly.
- `delete_instrument` cascades through orphaned trades/positions only via DB FKs. Backfill orphan rows before deleting historical reference data.
- Published images carry an SBOM and build provenance. Images built from version tags are
  also keylessly signed; verify them before deployment using the steps in
  [`deploy/README.md`](deploy/README.md). Main/edge images are not cosign-signed.

## Dependencies + provenance

We pin every dependency in `uv.lock`. The image workflow publishes SBOMs and provenance
for each pushed digest and signs version-tagged images with GitHub's OIDC identity. Verify
the signature and registry attestation before deploying a release image; the images are
private and require GHCR access.
