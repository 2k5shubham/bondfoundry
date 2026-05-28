# Postgres HA runbook

BondFoundry stores every audit row, every pending approval, and the
policy gate's snapshot in Postgres. A regulator-grade reference
implementation cannot defer the HA story to "your problem"; this
runbook gives a working starting point you can deploy or copy into
your existing template.

## Topology

We assume the **Patroni + etcd** template — battle-tested at every
mid-to-large fintech operating Postgres today. Two-node Patroni
clusters work; three or five (always an odd number) prevent
split-brain. Patroni handles leader election; PgBouncer fronts the
floating leader VIP.

```
                     ┌─────────────────┐
                     │  PgBouncer VIP  │
                     └────────┬────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
   ┌────▼────┐            ┌───▼────┐            ┌───▼────┐
   │ pg-1     │ stream   │ pg-2    │ stream   │ pg-3    │
   │ Patroni  │ ─────────│ Patroni │─────────│ Patroni │
   │ Leader   │          │ Replica │          │ Replica │
   └──────────┘          └─────────┘          └─────────┘
        │                     │                     │
        └─────────────┬───────┴─────────────────────┘
                      │
                ┌─────▼─────┐
                │   etcd    │  (3 nodes)
                └───────────┘
```

## What BondFoundry needs from Postgres

| Property | Why |
|---|---|
| Synchronous replication for `audit_events` writes | Tier-3 hash chain integrity. Lose an audit row and the next row hash is wrong. |
| Crash-safe `pending_approvals` | Approvers must not see ghosts. |
| Predictable `LISTEN/NOTIFY` delivery | Notifications dispatcher reads from `bondfoundry_audit_events` channel. |
| GIN indexes preserved on failover | `framework_ref` queries stay fast. |
| Logical decoding (optional) | Future Bloomberg/Refinitiv mirroring. |

Set `synchronous_commit = on` and `synchronous_standby_names = '*'`
on the leader. Patroni's default `synchronous_mode = true` enforces
this across failovers.

## Failover walkthrough

A leader failure scenario from a clean cluster:

1. **t=0** — `pg-1` (leader) loses network.
2. **t=10s** — `etcd` lease expires; Patroni elects `pg-2`.
3. **t=12s** — `pg-2` promoted; PgBouncer's `health_check` notices the
   new leader within one cycle (default 30s, drop to 5s for low RPO).
4. **t=15s** — engine REST + MCP reconnect via PgBouncer; existing
   transactions roll back, requests retry once.
5. **t=20s** — fastworker control plane re-acquires its advisory lock
   on the new leader. Workers continue draining from the queue.
6. **t=N** — `pg-1` rejoins as replica when reachable.

Reconnect behaviour is owned by `asyncpg` + SQLAlchemy. Engine startup
sets `pool_pre_ping=True` so stale connections are detected and
recycled at the next checkout.

## Verifying the hash chain after failover

A failover that loses a non-replicated commit would break the chain.
Run the verifier immediately after promotion:

```bash
bondfoundry-finos verify-chain --side engine
```

The hash chain verifier walks every row in `audit_events` and reports
the first divergence. If a row went missing during failover, the
report's `first_divergent_id` identifies it; backfill it from
whatever backup retains the missing transaction.

## Backup + restore

- `make backup` produces an age-encrypted `pg_dump` from the current
  leader. The age key is owned by the adopter; BondFoundry doesn't
  hold it.
- `make verify-restore` runs the full restore drill — see the
  [restore drill runbook](restore-drill.md).
