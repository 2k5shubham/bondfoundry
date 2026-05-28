# Restore drill runbook

The reference implementation ships a regularly-runnable restore drill
because auditors ask "can you actually restore?" and "I assume yes"
is not an answer.

## What the drill does

`bondfoundry-finos verify-restore` runs end-to-end:

1. Take an age-encrypted dump from the current leader.
2. Spin up a clean Postgres in a temporary container.
3. `pg_restore` the dump into the temp DB.
4. Run `alembic upgrade head` against the temp DB (catches dumps
   that predate the latest migration).
5. Walk the audit hash chain via the engine `verify_chain` function.
6. Run a synthetic seed against the restored DB and exercise a price
   + create_trade flow via the in-memory MCP harness.
7. Tar the report into the evidence pack.

A passing run gives the auditor a signed artefact: "as of <date>,
this dump produced a usable BondFoundry deployment with a valid
hash chain and a functional gate."

## Cadence

Quarterly minimum; nightly for tenants with strict RPO targets. CI
runs a minimal version of this drill on every PR via the
`evidence-pack-smoke` workflow.

## Walk-through

```bash
# Generate (or refresh) the age recipient key
export BONDFOUNDRY_BACKUP_RECIPIENT=age1qpw...     # public key
export BONDFOUNDRY_BACKUP_IDENTITY=~/.bf-restore.key  # private key

# Take a backup
make backup

# Restore + verify
make verify-restore

# Inspect the report
ls evidence/
```

A failing drill produces a `verify-restore.json` with the failing
stage + log excerpt. Fix the root cause before the next backup
window.

## When backups themselves are the threat

Backups copy the audit chain wholesale, which means a regulator can
audit a restored snapshot the same way they audit the live system.
Encrypt at rest with age, and rotate the recipient key on the same
cadence as your other long-lived secrets.
