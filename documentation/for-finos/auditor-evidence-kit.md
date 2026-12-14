---
description: What `bondfoundry-finos evidence-pack` produces and how an external auditor reads it.
---

# Auditor evidence kit

`bondfoundry-finos evidence-pack [--period 30d]` produces a single tarball containing everything an external auditor needs to assess BondFoundry's AIGF v2.0 conformance for a period.

## What's in the pack

```
evidence/<ulid>/
├── manifest.json                    # what the pack contains + which frameworks it references
├── aigf-mapping.md                  # canonical FINOS AIR-id → BondFoundry primitive table
├── cross-framework.json             # NIST / EU AI Act / ISO 42001 / SR 11-7 / OWASP / FFIEC / MAS / SEC mappings
├── policy-snapshot.yaml             # the `config/policy.yaml` in force during the period
├── eval-latest/
│   ├── report.json                  # 4-dimension + coverage scores
│   └── report.html                  # human-readable view
├── audit-extract.{jsonl,parquet}    # `audit_events` rows for the period (when run against a live DB)
├── chain-verification.json          # `bondfoundry-finos verify-chain` output
└── README.md                        # how to read this pack
```

## How auditors use it

1. **Open `manifest.json`** — confirms the pack id, period, and which adjacent frameworks the implementation cross-references. The auditor knows immediately which standards the implementation claims to satisfy.
2. **Open `aigf-mapping.md`** — every AIGF v2.0 risk + mitigation, with a `primitive` reference pointing to the BondFoundry source file + line where the control lives. The auditor can pull the source via the link to verify.
3. **Spot-check the audit extract.** Filter by `event_type IN ('APPROVAL_REQUESTED','APPROVAL_RESOLVED','POLICY_VIOLATION')` to see every gate decision. Each row carries verbatim `rule_text` + `rule_source` + `framework_ref`.
4. **Check chain integrity.** `chain-verification.json` shows the hash chain start, end, and any divergences. A clean verification is a one-line `ok: true` row; failures name the offending row id.
5. **Read the eval report.** The `policy` dimension's pass rate must be 100% — anything less is a control failure that surfaces in CI. The `coverage` dimension shows the % of AIGF risks with at least one passing test case.

## What's *not* in the pack

- Production data. The pack ships row counts + aggregates from the audit extract, never raw payloads when run against prod.
- Secrets. `BONDFOUNDRY_SESSION_SECRET`, OIDC client secrets, fastworker control-plane secrets are all redacted from `policy-snapshot.yaml`.
- Personal data beyond actor IDs. The PII redaction module (`pii_redaction.py`) is not wired into the request path yet ([#2](https://github.com/esploro-group/bondfoundry/issues/2)), so do not rely on it to keep personal data out of the audit log.

## Reproducibility

The same period + the same git SHA produce byte-identical packs (modulo timestamps in the audit extract). The `manifest.json` records the git SHA the pack was generated against.

## CI integration

The `evidence-pack-smoke` CI job runs the generator on every PR against a seeded demo database. The resulting pack is attached to the workflow run as an artifact. This guarantees the generator stays runnable; broken evidence-pack generation fails the PR.
