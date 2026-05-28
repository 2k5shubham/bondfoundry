---
description: Running the fastworker control plane and subworkers in production.
---

# Fastworker operations

Two console scripts:

- **`bondfoundry-control-plane`** — runs the discovery + queue process. One per cluster.
- **`bondfoundry-worker`** — runs a single subworker. Scale by adding replicas.

The control plane listens on `BONDFOUNDRY_FASTWORKER_CONTROL_PLANE` (default `tcp://0.0.0.0:6000`). Subworkers point at the same address.

Tasks live in `bondfoundry/workers/tasks.py` and are auto-registered when the module is imported. Cron schedules live in `bondfoundry/workers/schedules.py`.

Scaling:

- One worker per CPU core for CPU-bound tasks (pricing batches).
- More workers for I/O-bound tasks (curve provider HTTP fetches).
- Workers attribute as `engine:worker:<task_name>` in the audit log so operators can spot any task's footprint.

Telemetry: enable OpenTelemetry export via fastworker's env vars; spans correlate via `correlation_id` to the originating MCP call.
