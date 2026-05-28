# ADR 005 — Fastworker migration

## Status
Accepted (v0.2.0). Replaces Dramatiq + Redis.

## Context
Dramatiq + Redis required operating a broker. Brokerless task queues are now practical for the throughput class BondFoundry needs (1K–10K tasks/min).

## Decision
Use `fastworker` (NNG-based control plane + subworker model). Tasks live in `bondfoundry/workers/tasks.py`; cron schedules in `bondfoundry/workers/schedules.py`. Console scripts `bondfoundry-control-plane` + `bondfoundry-worker` wrap fastworker's CLI.

## Consequences
- Redis broker removed from compose; the `messaging/` pluggable bus abstraction is unaffected.
- Workers attribute as `engine:worker:<task_name>` for audit clarity.
- Cron is now a first-class capability (Dramatiq required a separate APScheduler).
- OpenTelemetry tracing available via fastworker's built-in hooks.
