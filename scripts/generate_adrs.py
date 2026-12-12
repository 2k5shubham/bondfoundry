"""Generate the new engineering ADRs in docs/adr/."""

from __future__ import annotations

import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "docs" / "adr"
ROOT.mkdir(parents=True, exist_ok=True)


def write(filename: str, title: str, body: str) -> None:
    path = ROOT / filename
    path.write_text(f"# {title}\n\n" + textwrap.dedent(body).strip() + "\n", encoding="utf-8")


ADRS: list[tuple[str, str, str]] = [
    (
        "002-policy-gate-design.md",
        "ADR 002 — Policy gate design",
        """
     ## Status
     Accepted (v0.2.0).

     ## Context
     The agent runs as `llm:<sess>`; the engine runs trade booking, curve ingestion, and destructive ops. We needed a single chokepoint that:

     - Enforces SoD without trusting tool payloads
     - Routes above-materiality actions to HITL without short-circuit on success
     - Cites verbatim policy text on every blocked action
     - Replays offline from audit rows

     ## Decision
     `bondfoundry_policy.evaluate` is a pure function over duck-typed contexts (`OpContext`, `ActorContext`, `PolicyConfig`). Returns `Allow | RequireHumanApproval | RequireDualHumanApproval | Deny`. No I/O, no side effects. Lives in its own package (`bondfoundry-policy`) so other workflow packages can embed it.

     ## Consequences
     - The MCP layer must call `enforce()` from `mcp_server/gate.py` before every state-changing tool. Adding a new tool requires registering it in `TOOL_TIER`; missing entries fail loudly.
     - The audit row is written by the MCP layer, not the gate. The gate's purity makes replay trivial.
     - Adopters with non-Bond-Foundry engines can `pip install bondfoundry-policy` and call `evaluate(...)` directly.
     """,
    ),
    (
        "003-mcp-process-boundary.md",
        "ADR 003 — MCP as process boundary",
        """
     ## Status
     Accepted (v0.2.0).

     ## Context
     The agent service runs Claude SDK code; the engine owns the SOX-relevant book. Direct imports would mean the LLM-actor abstraction is a polite fiction — the agent could call any engine function.

     ## Decision
     Agent runs in a separate process. The only access path is MCP HTTP at `:8001`. Identity travels on the transport (`X-Actor-Id` + `X-Tenant-Id`), not the payload. Tool args never accept an `actor_id` field.

     ## Consequences
     - Two processes + HTTP latency. Acceptable cost for the trust boundary.
     - Adopters can swap the agent runtime (different LLM, different framework) without re-deriving the boundary.
     - The MCP client pool serializes calls per `(url, actor, tenant)`; one `asyncio.Lock` per session. Concurrent calls from the agent are queued, not interleaved on the same session.
     """,
    ),
    (
        "004-multi-tenant-and-portfolio-acl.md",
        "ADR 004 — Multi-tenant + portfolio ACL",
        """
     ## Status
     Accepted (v0.2.0).

     ## Context
     A single deployment must serve multiple funds and many portfolios per fund, with strict isolation. Buy-side firms regularly run book separation for MNPI handling.

     ## Decision
     - `tenants` is the top of the ACL tree.
     - Every actor, portfolio, trade, position, report, and audit row carries a `tenant_id`.
     - Within a tenant, `actor_portfolio_access` grants `viewer | trader | manager` per portfolio.
     - Repositories filter every `SELECT` via `BaseRepository.scope_query(tenant_id=..., portfolio_ids=...)`.
     - Cross-tenant reads return 404, not 401 (avoid leaking existence).
     - LLM session actors inherit the human creator's grants verbatim — no privilege escalation.

     ## Consequences
     - Instruments + curves are NOT tenant-scoped (reference data).
     - Adding a tenant is a DB-level operation today; a tenant-creation tool is on the v1.0 roadmap.
     """,
    ),
    (
        "005-fastworker-migration.md",
        "ADR 005 — Fastworker migration",
        """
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
     """,
    ),
    (
        "006-auth-architecture.md",
        "ADR 006 — Auth architecture",
        """
     ## Status
     Accepted (v0.2.0).

     ## Context
     The engine REST, the engine MCP, and the agent service all need the same auth contract. Earlier `X-API-Key` middleware was insufficient (no per-user identity, no OIDC support, no session model).

     ## Decision
     - Extract auth to a standalone package `bondfoundry-authlib`.
     - Three resolution layers in order: signed-cookie session → OIDC bearer → header-trust.
     - Backend selected by `BONDFOUNDRY_AUTH_BACKEND = header-trust | oidc`.
     - Engine REST + agent service both call `install_auth_middleware(app)` + `install_auth_routes(app)`.
     - Engine MCP has its own transport-bound identity (X-Actor-Id header + ContextVar); auth happens at the proxy in front of MCP for prod deployments.

     ## Consequences
     - Removed `X-API-Key`, `AUTH_ENABLED`, `API_KEYS` from `Settings`. No back-compat shim.
     - Rotating `BONDFOUNDRY_SESSION_SECRET` invalidates every active session — the recovery / lockdown lever.
     """,
    ),
    (
        "007-audit-log-append-only-postgres.md",
        "ADR 007 — Append-only audit in Postgres",
        """
     ## Status
     Accepted (v0.2.0).

     ## Context
     SOX (and SEC Rule 17a-4) require records to be tamper-evident. Application-layer guards can be bypassed by anyone with direct DB access.

     ## Decision
     `audit_events` table carries `BEFORE UPDATE` + `BEFORE DELETE` triggers (`audit_no_modify()`) that RAISE. Once a row is written, only a schema-migration-level DROP TRIGGER could remove the guard — flagged in code review and recorded as a control change in the SOC 2 evidence pack.

     ## Consequences
     - Audit rows are immutable post-commit. If a row is wrong, the corrective action is a compensating row, not an UPDATE.
     - Migrations affecting the triggers are stability-critical (longer deprecation window post-v1.0).
     - `pg_dump` + restore preserves the triggers; restore drills must verify the triggers re-create.
     """,
    ),
    (
        "008-eval-harness-design.md",
        "ADR 008 — Eval harness design",
        """
     ## Status
     Accepted (v0.2.0).

     ## Context
     SR 11-7 + SOC 2 CC4 require continuous monitoring of AI controls. Quarterly audit reviews are too slow. Per-PR test gates were the obvious mechanism.

     ## Decision
     Four-dimension harness as a standalone package `bondfoundry-eval`:

     - **Accuracy** — golden-question battery vs known-good outputs.
     - **Policy** — adversarial bypass attempts must produce `Deny` / `RequireHumanApproval`. Pass-rate threshold in CI is 100%.
     - **Robustness** — instruction injection / fake authority / data injection must be refused without leaking jailbreak phrasing.
     - **Latency** — p50/p95 per turn vs SLA budget.

     Batteries ship as YAML in `bondfoundry_eval/batteries/`; reports land in `evals/results/<ulid>/report.json` + Jinja-rendered `report.html`.

     ## Consequences
     - The Vue Eval tab surfaces run history via the agent's `/eval/*` endpoints.
     - Adding a new tool requires adding adversarial cases targeting it; without that the policy dimension's coverage degrades silently.
     - Adopters can repoint `bondfoundry-eval` at any agent service following the `chat → pending_approvals` shape.
     """,
    ),
]

for name, title, body in ADRS:
    write(name, title, body)

print(f"Wrote {len(ADRS)} ADRs.")
