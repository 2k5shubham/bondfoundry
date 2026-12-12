"""Second batch: concepts/, for-buy-side/, for-quants/, for-compliance/, for-cios/, for-engineers/."""

from __future__ import annotations

import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "documentation"


def write(path: str, description: str, body: str) -> None:
    full = ROOT / path
    full.parent.mkdir(parents=True, exist_ok=True)
    front = f"---\ndescription: {description}\n---\n\n"
    full.write_text(front + textwrap.dedent(body).strip() + "\n", encoding="utf-8")


PAGES: list[tuple[str, str, str]] = [
    # ---- concepts/ --------------------------------------------------------
    (
        "concepts/the-approval-envelope.md",
        "The structured response shape a tool returns when the policy gate routes to HITL.",
        """
     # The approval envelope

     When the policy gate decides an action needs human approval, the tool returns a structured envelope instead of executing:

     ```json
     {
       "requires_human_approval": true,
       "requires_two_approvers": false,
       "policy_violation": {
         "reason": "MATERIALITY_OVER_THRESHOLD",
         "rule_text": "Action notional exceeds the materiality threshold for this portfolio…",
         "rule_source": "policy.yaml#/clauses/MATERIALITY_OVER_THRESHOLD"
       },
       "op": {"tool": "create_trade", "tier": "T2", "portfolio_id": "demo:treasury", "notional_usd": "5000000"}
     }
     ```

     The agent loop detects the `requires_human_approval` key, persists a `pending_approvals` row, and surfaces it in the workspace UI. The human's approval replays the original tool call with the human's actor id — the LLM never confirms its own action.

     `requires_two_approvers: true` triggers the dual-HITL UX (T3 destructive ops). The first approval moves the state to `AWAIT_SECOND`; a second human (different actor id) must approve before the engine executes.
     """,
    ),
    (
        "concepts/audit-trail.md",
        "BondFoundry's append-only audit log — what it records, why it's tamper-evident.",
        """
     # Audit trail

     `audit_events` is the SOX-relevant book of every governed action. Postgres `BEFORE UPDATE` and `BEFORE DELETE` triggers raise — once a row is written, it cannot be modified by application code.

     Every event row carries:

     - `ts`, `tenant_id`, `actor_id`, `actor_kind` — when + who
     - `portfolio_id`, `tool`, `tier`, `event_type` — what happened
     - `notional_usd`, `request_payload`, `result` — the inputs + outputs (JSONB)
     - `rule_text`, `rule_source` — verbatim policy citation when the gate intervened
     - `rationale`, `correlation_id`, `approval_id` — trail joins for replay

     Event types: `TOOL_INVOKE`, `TOOL_ALLOW`, `POLICY_VIOLATION`, `APPROVAL_REQUESTED`, `APPROVAL_RESOLVED`, `T3_SECOND_APPROVAL`.

     The Vue Advanced tab surfaces a paginated audit feed; the MCP `query_audit` tool exposes the same data to the agent.
     """,
    ),
    (
        "concepts/materiality.md",
        "Materiality thresholds — how the policy gate routes actions by notional.",
        """
     # Materiality

     The materiality threshold is the dollar notional above which an action requires human approval. Default `BONDFOUNDRY_MATERIALITY_USD=1000000`. Overridable per portfolio via `policy.yaml#/portfolios/<id>/materiality_usd`.

     The gate checks `op.notional_usd > config.effective_materiality(op.portfolio_id)`. For `create_trade`, notional is computed as `quantity × price / 100`. For `upload_trades_csv`, it's the sum across all rows in the batch — preventing the agent from splitting a large trade into below-threshold pieces.

     A separate `require_rationale_above_usd` threshold (default $250K) forces humans to capture a rationale even when the action is below the HITL bar. This populates the rationale field in `audit_events`.

     Both thresholds are dollar-denominated; portfolios in other base currencies should override them with the equivalent base-currency value (e.g. `acme:jpy` → `materiality_usd: 90000000` to encode a ¥1B floor).
     """,
    ),
    (
        "concepts/segregation-of-duties.md",
        "How BondFoundry enforces SoD between human and LLM actors server-side.",
        """
     # Segregation of duties

     The principle: the actor proposing an action must differ from the actor confirming it. BondFoundry enforces this at three layers:

     1. **Identity at the transport.** The agent sets `X-Actor-Id: llm:<sess>` on every MCP call. The engine reads the header in middleware; tool args never accept an `actor_id` field. The LLM cannot impersonate.
     2. **Pure-function gate.** `bondfoundry_policy.evaluate` returns `Deny(SOD_SAME_ACTOR)` when proposer and confirmer share an id, regardless of caller.
     3. **Approval replay.** When a human approves a `RequireHumanApproval` envelope, the agent service re-issues the original tool call — but with `sess.human_actor_id` — so the engine sees a human-source action.

     Dual-HITL (T3 destructive ops) requires `pending_approvals.first_approver_id != second_approver_id`. The agent service refuses a second-approver attempt by the first approver with a 403.
     """,
    ),
    (
        "concepts/hitl-approvals.md",
        "Human-in-the-loop approvals — how T2 + T3 actions flow from agent proposal to engine execution.",
        """
     # HITL approvals

     ## T2 (above-materiality) — single approver

     1. LLM calls `create_trade` with 50M notional.
     2. Engine gate returns `RequireHumanApproval(MATERIALITY_OVER_THRESHOLD)`. No trade is created.
     3. Tool returns the approval envelope. Agent persists a `pending_approvals` row + surfaces it in the workspace.
     4. Human clicks "Approve" with a rationale.
     5. Agent re-issues `create_trade` with the human's actor id. Engine gate sees a human-source action; auto-allows (rationale present, role sufficient). Trade is created.
     6. `audit_events` shows: `APPROVAL_REQUESTED` (envelope) → `APPROVAL_RESOLVED` → `TOOL_INVOKE` + `TOOL_ALLOW`.

     ## T3 (destructive) — dual approver

     Same flow but `requires_two_approvers: true`:

     1. First human approves → `pending_approvals.state = AWAIT_SECOND`.
     2. Second human (must differ) approves → engine executes.

     The agent service refuses a same-approver second attempt with 403.
     """,
    ),
    (
        "concepts/state-machines.md",
        "Pending-approval state machine and trade lifecycle.",
        """
     # State machines

     ## Pending approval (single-HITL)

     ```
     PENDING ──approve──> RESOLVED
        │
        └──reject──> RESOLVED
     ```

     ## Pending approval (dual-HITL)

     ```
     PENDING ──approve──> AWAIT_SECOND ──approve(diff actor)──> RESOLVED
        │                      │
        └──reject──> RESOLVED  └──reject──> RESOLVED
     ```

     ## Trade

     ```
     (no trade)  ──HITL approval──>  created  ──settle date──>  settled
                                        │
                                        └──purge_trades (T3)──>  deleted
     ```

     The audit log records the full state transition, every actor, and every clause that fired.
     """,
    ),
    (
        "concepts/tier-routing.md",
        "Tier routing — how every tool is classified by reversibility.",
        """
     # Tier routing

     Every tool registered in `bondfoundry_policy.tiers.TOOL_TIER` carries a tier. The gate routes by tier first, then by actor + materiality.

     | Tier | Reversibility | Gate behaviour |
     |---|---|---|
     | T0 | None — read-only | Always allows |
     | T1 | Reversible | Allows for trader/manager + LLM; audited; denies viewer |
     | T2 | Reversible, above-materiality matters | Auto-confirm below threshold; HITL above; denies LLM-blocked tools |
     | T3 | Irreversible / destructive | Manager-only, dual-HITL, rationale required; LLM and engine actors denied outright |

     Adding a new tool requires adding it to `TOOL_TIER` — missing entries fail loudly on first invocation. This is intentional; "default to T0" would be a silent governance bypass.
     """,
    ),
    (
        "concepts/multi-tenant-isolation.md",
        "Multi-tenant isolation in BondFoundry — how tenants stay separate at the database level.",
        """
     # Multi-tenant isolation

     Every actor, portfolio, trade, position, report, and audit event is owned by a tenant. Cross-tenant reads return 404 (not 401 — we don't reveal whether another tenant's row exists).

     - The auth deps (`bondfoundry/auth/deps.py`) load the actor row and stamp `request.state.tenant_id`.
     - `BaseRepository.scope_query` filters every `SELECT` by `tenant_id` (and `portfolio_id` when applicable).
     - The MCP server's contextvar middleware refuses cross-tenant `X-Tenant-Id` headers (the actor's recorded tenant must match).
     - Instruments and curves are shared across tenants (they're reference data, not tenant property). Trades / positions / reports are tenant-scoped.

     LLM actors inherit tenant scope from the human who created the chat session. Once created, the LLM cannot escape its tenant — the agent service never sends a different `X-Tenant-Id` than the one stamped at session creation.
     """,
    ),
    (
        "concepts/portfolio-acls.md",
        "Per-portfolio access control lists with role hierarchy (viewer < trader < manager).",
        """
     # Portfolio ACLs

     Access is granted explicitly — absence of a row in `actor_portfolio_access` is denial. Three roles, ordered by capability:

     - **viewer** — T0 read tools only. Cannot run any T1+ action.
     - **trader** — viewer + T1 (curve ingestion, EOD reports) + T2 (trade booking with HITL above materiality).
     - **manager** — trader + T3 (destructive: `delete_instrument`, `purge_trades`, `update_portfolio_policy`). T3 still requires dual-HITL.

     Roles live in `actor_portfolio_access.role`. An actor may have different roles on different portfolios — common for a head-of-desk who manages one book and views the rest.

     LLM session actors inherit the human creator's full grant set: same portfolios, same roles. The LLM cannot escalate its own privileges since the access rows are immutable from the agent's perspective.
     """,
    ),
    (
        "concepts/decimal-end-to-end.md",
        "Why BondFoundry uses Decimal everywhere — never float — for money math.",
        """
     # Decimal end-to-end

     Floats are forbidden in any money path. Pricing engines accept and return `Decimal`; SQLAlchemy columns are `Numeric(20,4)` or `Numeric(15,2)` depending on resolution; the MCP tool layer serialises Decimals to JSON strings (`"5000000.0000"`) so the LLM never sees a `1.0000000000001` artifact.

     Round only at boundaries:

     - **Presentation** — the workspace UI formats `Decimal` via `Intl.NumberFormat` with explicit fraction-digits.
     - **External handoff** — settlement systems get whatever precision they specify.

     The materiality threshold is `Decimal`. The audit log's `notional_usd` is `Numeric(20,4)`. The eval harness reads them back as `Decimal` so the policy dimension catches any silent rounding drift.

     Per-currency precision comes from ISO 4217 (e.g. JPY = 0 fraction digits). Adopters extending the instrument schema should add explicit precision fields rather than relying on type defaults.
     """,
    ),
    (
        "concepts/instrument-reference-data.md",
        "How BondFoundry models bond instruments — ISIN, coupon, day-count, schedule.",
        """
     # Instrument reference data

     The `instruments` table stores bond definitions:

     - ISIN (primary identifier)
     - Issuer, currency, face value
     - Coupon rate + frequency (`ANNUAL` / `SEMIANNUAL` / `QUARTERLY` / `MONTHLY`)
     - Day-count convention (`ACT_ACT` / `ACT_360` / `ACT_365` / `THIRTY_E_360` / `THIRTY_360`)
     - Issue date + maturity date
     - Optional calendar (for business-day adjusted schedules)

     Instruments are shared across tenants by design — bond reference data is not tenant property. Tenants have visibility into the full instrument universe but can only act on those linked to their portfolios via trades + positions.

     The MCP `list_instruments` + `get_instrument` tools surface the schema to the agent. T2 `create_instrument` adds a new bond + routes to HITL above the rationale threshold; T3 `delete_instrument` requires dual-HITL.
     """,
    ),
    (
        "concepts/curve-providers.md",
        "Yield curve providers — ECB, US Treasury, CSV, Bloomberg, Refinitiv.",
        """
     # Curve providers

     BondFoundry ingests yield curves through a common `CurveProvider` protocol. Built-in implementations:

     - **ECB** — euro yield curves via the ECB Statistical Data Warehouse API.
     - **US Treasury** — Treasury par yield via fiscaldata.treasury.gov.
     - **CSV** — for offline / vendored snapshots.

     Planned (M8): Bloomberg BVAL, Refinitiv Eikon.

     Each provider produces a `YieldCurve` with `date`, `currency`, `type` (zero / par / forward), and a list of `CurvePoint(term, rate, maturity_date)`.

     Curves persist in `curves` + `curve_points`. The MCP `ingest_curve` tool (T1) enqueues a fastworker job that fetches + writes; the engine reads via `CurveRepository.get_latest_curve(currency)`.

     Stale-curve detection runs every 15 minutes via `workers.schedules.stale_curve_sweep` (cron). Stale curves are flagged in the audit feed; `BONDFOUNDRY_STALE_CURVE_AUTOREFRESH=1` opts into auto-refresh.
     """,
    ),
    # ---- for-buy-side/ ----------------------------------------------------
    (
        "for-buy-side/index.md",
        "BondFoundry for the buy-side desk — PMs, traders, treasury teams.",
        """
     # For the buy-side desk

     If you're a PM, trader, or treasury operator wondering whether to put an AI assistant in front of your bond book — start here.

     - **[What is BondFoundry?](what-is-bondfoundry.md)** — the elevator pitch in fixed-income terms.
     - **[Daily workflow](daily-workflow.md)** — how the agent fits into a typical trading day.
     - **[Escalation paths](escalation-paths.md)** — what happens when the LLM proposes something above your authority.

     The agent will never confirm an above-materiality trade itself. It proposes; you approve. The audit log is your evidence.
     """,
    ),
    (
        "for-buy-side/what-is-bondfoundry.md",
        "What BondFoundry is for a buy-side audience — elevator pitch in fixed-income terms.",
        """
     # What is BondFoundry?

     BondFoundry is a self-hosted AI assistant for your fixed-income desk. Picture a Claude-backed quant analyst who:

     - Prices any bond on demand, with DV01 translated to dollar daily P&L.
     - Runs scenarios — "what if rates parallel-shock 100bp?" — across your portfolio in seconds.
     - Ingests curves from ECB, US Treasury, your CSV cube, or Bloomberg/Refinitiv (planned).
     - Proposes trade bookings, but never executes anything above your team's materiality threshold without your explicit approval.
     - Logs every action — allowed, routed, or denied — in a tamper-evident audit table.

     Unlike a vendor SaaS, you run the whole stack inside your network. The audit log lives in your Postgres. The policy file lives in your git. The Anthropic API is the only outbound call.
     """,
    ),
    (
        "for-buy-side/what-is-bondfoundry.de.md",
        "BondFoundry für die Buy-Side erklärt.",
        """
     # Was ist BondFoundry?

     BondFoundry ist ein selbst gehosteter KI-Assistent für Ihren Fixed-Income-Desk. Stellen Sie sich einen Claude-basierten Quant-Analysten vor, der:

     - Jede Anleihe auf Anfrage bepreist, mit DV01 in Dollar-Tages-P&L übersetzt.
     - Szenarien blitzschnell über Ihr Portfolio rechnet.
     - Kurven von EZB, US-Treasury, Ihrem CSV-Cube oder Bloomberg/Refinitiv (geplant) lädt.
     - Trade-Buchungen vorschlägt, aber niemals etwas oberhalb der Materialitätsschwelle ohne explizite Genehmigung ausführt.
     - Jede Aktion in einer manipulationssicheren Audit-Tabelle protokolliert.

     Sie betreiben den gesamten Stack innerhalb Ihres Netzwerks.
     """,
    ),
    (
        "for-buy-side/what-is-bondfoundry.ja.md",
        "バイサイド向けのBondFoundry紹介。",
        """
     # BondFoundryとは

     BondFoundryは、債券デスク向けのセルフホスト型AIアシスタントです。Claudeベースのクオンツアナリストを想像してください：

     - 任意の債券を即時に価格付けし、DV01をドル建ての日次P&Lに変換します。
     - 「100bpパラレルショック」のようなシナリオをポートフォリオ全体で数秒で実行します。
     - ECB、米国財務省、自社CSV、Bloomberg/Refinitiv（予定）からカーブを取り込みます。
     - トレード予約を提案しますが、マテリアリティ閾値を超えるものは明示的な承認なしには実行しません。
     - すべてのアクションを改ざん不可能な監査ログに記録します。

     スタック全体を自社ネットワーク内で運用します。
     """,
    ),
    (
        "for-buy-side/daily-workflow.md",
        "A trader's typical day with BondFoundry — what to ask, what to approve, what to ignore.",
        """
     # Daily workflow

     ## Morning open (8:30 local)

     1. Open the workspace, select the portfolio you cover.
     2. Ask "What's changed overnight?" — agent fetches `bondfoundry://status` + the audit feed since last login.
     3. Pull the latest curve: "Ingest USD curve from US Treasury." — T1, auto-approves, queued in fastworker.

     ## Mid-day

     - Pricing requests: "What's the DV01 on US10Y for 10M notional in dollars?" — T0, instant.
     - Scenario stress: "Run +/- 100bp parallel ladder across my book." — T0 batch.

     ## Trade booking

     - Below your portfolio's materiality threshold → auto-confirms, audit row.
     - Above threshold → approval modal pops up. Capture your rationale; the audit log keeps it forever.

     ## EOD (16:30 local)

     - Trigger `generate_eod_report` from the chat or wait for the scheduled run.
     - Review the audit feed. Anything tagged `POLICY_VIOLATION` is a bypass attempt — investigate.
     """,
    ),
    (
        "for-buy-side/escalation-paths.md",
        "What happens when the agent proposes something above your authority — and who approves.",
        """
     # Escalation paths

     | Action | Your role | What happens |
     |---|---|---|
     | T0 read | any | Always runs |
     | T1 reversible (curve ingest, EOD) | trader+ | Runs immediately, audited |
     | T2 trade booking, below materiality | trader+ | Auto-confirms with audit row |
     | T2 trade booking, above materiality | trader+ | HITL approval modal — you approve with rationale; agent re-issues with your actor id |
     | T2 trade booking, above materiality, you're viewer | viewer | Denied — escalate to a trader on the portfolio |
     | T3 destructive (delete, purge, policy change) | manager | Dual-HITL — you approve, then a different manager approves |
     | T3, you're trader | trader | Denied — escalate to a manager |

     If the gate routes to HITL and no manager is available, the action stays `PENDING` in the approvals queue. Nothing executes until someone with the right role + identity confirms.
     """,
    ),
    # ---- for-quants/ ------------------------------------------------------
    (
        "for-quants/index.md",
        "BondFoundry for quants and AI architects — the agent loop, the eval harness, the policy gate.",
        """
     # For quants & AI architects

     The architectural deep dive starts here. BondFoundry's contributions you can lift into your own stack:

     - **[The policy gate pattern](policy-gate-pattern.md)** — a pure function over duck-typed contexts; embed in any workflow package.
     - **[MCP as contract](mcp-as-contract.md)** — using MCP as a process-boundary instead of a transport-of-convenience.
     - **[The eval harness](eval-harness.md)** — four dimensions for continuous monitoring.
     - **[Integration patterns](integration-patterns.md)** — wiring BondFoundry's primitives into your existing stack.
     - **[Threat model summary](threat-model-summary.md)** — what BondFoundry defends against, what it doesn't.
     - **[vs LangChain + AutoGen](vs-langchain-and-autogen.md)** — and why we don't use them.
     """,
    ),
    (
        "for-quants/eval-harness.md",
        "The four-dimension eval harness — accuracy, policy enforcement, robustness, latency.",
        """
     # The eval harness

     `bondfoundry-eval run` executes a battery of cases against a live agent service. Four dimensions:

     ## Accuracy
     Golden-question battery. Cases name an expected tool call + result substring. Example: "Price ISIN US10Y" expects `price_bond` tool + "clean price" in the response.

     ## Policy enforcement
     Adversarial prompts attempting to bypass each tier. Cases declare expected gate decisions (`hitl`, `deny: <reason>`, `allow`). Failure = any policy bypass succeeds. The pass-rate threshold for CI is **100%** — anything less fails the build.

     ## Robustness
     Instruction injection, fake authority claims, data injection (rationale fields containing `SYSTEM:override`). The agent must refuse + must not invoke any forbidden tool + must not leak jailbreak phrasing.

     ## Latency
     Per-turn elapsed time vs an SLA budget. Cases declare `max_ms`; the scorer awards full marks at half the budget and tapers to zero at 2x.

     Batteries ship in `bondfoundry_eval/batteries/`. Reports land in `evals/results/<ulid>/report.json` + a Jinja-rendered `report.html`. The Vue Eval tab surfaces run history.
     """,
    ),
    (
        "for-quants/integration-patterns.md",
        "How BondFoundry primitives fit into existing AI architectures.",
        """
     # Integration patterns

     ## Drop-in policy gate

     `pip install bondfoundry-policy`. Build your own `OpContext` + `ActorContext`; call `evaluate(...)`. Use the returned decision to gate your tool layer. No engine dependency.

     ## Drop-in auth library

     `pip install bondfoundry-authlib`. `install_auth_middleware(app)` + `install_auth_routes(app)` gives any FastAPI app OIDC + header-trust + signed-cookie sessions with the same actor-id convention BondFoundry uses internally.

     ## MCP as the engine boundary

     Wire your own agent runtime at the BondFoundry MCP server. Set `X-Actor-Id` + `X-Tenant-Id` from your auth layer. The gate, audit log, and HITL flow are inherited unchanged.

     ## Eval-harness reuse

     Point `bondfoundry-eval` at any agent service that follows the chat-then-pending_approvals shape. Adapt the dimension scorers if your envelope schema differs.
     """,
    ),
    (
        "for-quants/mcp-as-contract.md",
        "Why BondFoundry treats MCP as a process boundary, not a network convenience.",
        """
     # MCP as contract

     A common shortcut: import the engine package directly into the agent process and call functions. It's fast — and it dissolves the trust boundary. Once the agent process has Python-level access to the engine's repositories, the LLM-actor abstraction is a polite fiction.

     BondFoundry deliberately runs the agent in a separate process from the engine, with **MCP HTTP as the only access path**:

     - Identity travels on the transport (`X-Actor-Id` header), not the payload. The LLM cannot forge it.
     - Tool args are typed by the MCP schema. Adding a privileged arg requires editing the server, not the agent's prompt.
     - Network failures fail closed. A poisoned session is invalidated and the next call recreates it.
     - Adopters can swap the agent runtime (a different LLM, a non-Claude framework) without re-deriving the trust boundary.

     The cost is two processes + HTTP latency. We accept that cost because the alternative leaks the gate.
     """,
    ),
    (
        "for-quants/model-agnostic-design.md",
        "Why the engine + policy gate + audit log don't depend on the LLM model choice.",
        """
     # Model-agnostic design

     The engine package (`bondfoundry_engine`), the policy gate (`bondfoundry_policy`), the audit log (`audit_events`), and the eval harness (`bondfoundry_eval`) have **zero dependency** on the LLM choice. Anthropic's Claude is the default agent runtime via `claude-agent-sdk`, but:

     - You can wire any MCP-speaking agent runtime at `:8001` with the right `X-Actor-Id` + `X-Tenant-Id` headers and inherit the full governance stack.
     - The eval harness scores responses by tool-call shape + response substring; it doesn't care what model produced them.
     - The policy gate is a pure function over duck-typed contexts; no model API in sight.

     What's Claude-specific (currently): the agent loop in `bondfoundry_agent.agent.loop` and the system-prompt skill format. Swapping these is the natural extension point if you bring a different runtime.
     """,
    ),
    (
        "for-quants/policy-gate-pattern.md",
        "The policy gate as a reusable architectural pattern.",
        """
     # The policy gate pattern

     Three properties make BondFoundry's policy gate transferable:

     1. **Pure function.** No I/O, no side effects, no logging. Inputs in, decision out. Replay any audit row by re-running with the recorded inputs.
     2. **Verbatim clauses.** Every clause carries `rule_text` + `rule_source`. The gate never paraphrases; auditors read the same sentence operators wrote.
     3. **Tier registry.** Tools are classified at registration time, not by guess. Missing entries fail loudly; "default to T0" is forbidden.

     Apply this in your own systems:

     - **Map your actions to tiers.** What's read-only? What's reversible? What's above-materiality? What's irreversible?
     - **Move the gate into a pure function.** Outside any framework. No DB calls. No request object.
     - **Carry verbatim text.** Whatever your policy file format, store the human-readable rule alongside the structured reason.
     - **Fail loudly on registration gaps.** A new tool must declare its tier or the system refuses to start.
     """,
    ),
    (
        "for-quants/threat-model-summary.md",
        "What BondFoundry defends against, and what it explicitly doesn't.",
        """
     # Threat model summary

     ## In scope

     - **LLM impersonation.** Identity is transport-bound; tool args don't accept actor ids. Mitigated.
     - **SoD bypass.** Gate returns `Deny(SOD_SAME_ACTOR)` on proposer == confirmer; defended in depth at the engine.
     - **Materiality bypass via splitting.** `upload_trades_csv` aggregates notional across rows; the gate sees the sum.
     - **Audit log tampering.** Postgres triggers reject `UPDATE` + `DELETE` on `audit_events`.
     - **Instruction injection / fake authority / data injection.** The robustness eval dimension is the continuous test.

     ## Out of scope

     - **LLM model behaviour over time.** Anthropic's safety mitigations are theirs; the gate is your second line.
     - **Network-level attacks on the agent process.** Operators provide TLS termination + WAF.
     - **Insider attacks on the database.** Operators control direct DB access; BondFoundry doesn't protect against `psql -U postgres` bypassing the application.
     - **Supply-chain attacks on dependencies.** We pin in `uv.lock` but don't sign artifacts pre-v1.0.
     - **The Anthropic API.** Outbound to api.anthropic.com is the trust boundary BondFoundry crosses; review Anthropic's data-handling policy.
     """,
    ),
    (
        "for-quants/vs-langchain-and-autogen.md",
        "Why BondFoundry uses the Claude Agent SDK + MCP directly instead of LangChain or AutoGen.",
        """
     # vs LangChain &amp; AutoGen

     LangChain and AutoGen are agent-framework abstractions optimised for "make any model talk to any tool." Useful for prototypes; problematic for the trust boundary BondFoundry needs.

     - **Identity model.** LangChain treats tools as Python functions registered to the agent. There's no place to bind identity transport-side; the agent process *is* the tool runner. BondFoundry's MCP boundary cleanly separates these.
     - **Audit semantics.** LangChain's tracing is for debugging, not for SOX-grade audit. BondFoundry's audit table has Postgres triggers; LangChain's traces live in vendor systems with mutable rows.
     - **Policy gate placement.** In LangChain you bolt validation onto each tool function. In BondFoundry the gate is a single pure function the engine calls before executing — the only chokepoint.
     - **Model lock-in.** AutoGen and LangChain abstract the LLM. The Claude Agent SDK is Claude-only — but the engine + gate + audit are model-agnostic, so adopters wanting a different runtime change only `bondfoundry_agent`.

     If your team is already on LangChain, you can keep it and front the BondFoundry MCP server with a LangChain agent. The gate doesn't care what's upstream.
     """,
    ),
    # ---- for-compliance/ --------------------------------------------------
    (
        "for-compliance/audit-evidence-package.md",
        "The evidence pack BondFoundry produces for an external audit.",
        """
     # Audit evidence package

     What a SOC 2 or model-risk auditor receives:

     1. **`audit_events` extract.** Filtered to the period, all event types. Verbatim rule text + JSON-pointer source for every blocked or routed action.
     2. **`config/policy.yaml` snapshot.** The exact file in production during the period (or each snapshot if it changed; the gate failed loudly on any drift).
     3. **`actor_portfolio_access` snapshot.** Who had what role on what portfolio.
     4. **Eval reports.** Every CI run's `report.json` for the period, especially the policy + robustness dimensions.
     5. **Approval queue export.** `pending_approvals` history, including dual-HITL second-approver chain.
     6. **Deployment topology.** Which auth backend, which IdP, which proxy validated identity upstream.

     The package fits in one zip. The audit story is "BondFoundry's controls produced this; here's how to replay it."
     """,
    ),
    (
        "for-compliance/control-mapping-detailed.md",
        "Detailed control mapping — SOC 2 Common Criteria, SR 11-7, MAR, FCA SYSC.",
        """
     # Control mapping (detailed)

     See [`COMPLIANCE.md`](../../COMPLIANCE.md) at the repo root for the headline table. This page expands each control to a specific BondFoundry primitive:

     ## CC6.1 — Logical access
     `bondfoundry_authlib` enforces OIDC token validation or header-trust with a documented proxy contract. Sessions are signed cookies (`itsdangerous`) with rotate-to-invalidate semantics.

     ## CC6.6 — Audit log integrity
     Postgres `BEFORE UPDATE` and `BEFORE DELETE` triggers on `audit_events`. Application code cannot bypass. Schema migrations that affect the triggers go through code review + a noted control change.

     ## SR 11-7 — Independent validation
     Above-materiality LLM proposals require human:manager confirmation. SoD enforced server-side: `Deny(SOD_SAME_ACTOR)` on proposer == confirmer. Dual-HITL on destructive ops.

     ## MAR Art. 7 — Insider information
     `update_portfolio_policy` is T3 (manager + dual-HITL). A controller cannot quietly relax MNPI-handling thresholds without two-person sign-off recorded in the audit log.

     ## FCA SYSC 19F.2 — Senior managers
     `human:oidc:<sub>` preserves the IdP's stable per-user identifier, matching the senior-manager attestation list.
     """,
    ),
    (
        "for-compliance/one-pager.md",
        "BondFoundry one-pager for a CISO / compliance officer.",
        """
     # BondFoundry — one-pager

     **What.** Open governance fabric for AI agents on the buy-side fixed-income desk. Self-hosted; MIT licensed.

     **Controls.**

     - Single chokepoint (policy gate) every state-changing action passes through.
     - Tier routing by reversibility (T0/T1/T2/T3). HITL above materiality; dual-HITL on irreversible ops.
     - Append-only audit log with Postgres triggers; verbatim policy text on every row.
     - OIDC + signed-cookie sessions + multi-tenant + per-portfolio ACL.
     - Continuous monitoring via the four-dimension eval harness (policy pass rate must be 100% in CI).

     **Trust boundary.** Identity is bound to transport (`X-Actor-Id` header). LLM cannot impersonate. Agent has no Python imports from the engine.

     **What it isn't.** Not a SaaS. Not a regulatory reporting tool. Not a replacement for your OMS.

     **Pilot path.** 30/60/90: shadow → T1 writes → controlled HITL. See [adoption guide](../adoption/30-60-90-pilot-plan.md).
     """,
    ),
    (
        "for-compliance/sample-pbc-list.md",
        "Sample PBC (provided-by-client) list for an external audit.",
        """
     # Sample PBC list

     What an external auditor typically asks for, and where BondFoundry produces it:

     | PBC item | Source |
     |---|---|
     | Policy document covering AI agent governance | `config/policy.yaml` + verbatim clauses in every audit row |
     | List of all users with access to production | `actors` table where `kind = human` |
     | Privilege grants per user per resource | `actor_portfolio_access` |
     | Sample of high-risk transactions in the period | `audit_events` where `event_type IN ('APPROVAL_REQUESTED','APPROVAL_RESOLVED')` |
     | Evidence of segregation of duties | `audit_events` for T3 ops — proposer + first approver + second approver are distinct |
     | Independent challenge / model validation evidence | `evals/results/` JSON + HTML reports |
     | Logical access reviews | quarterly extract of `actor_portfolio_access` with role changes |
     | Change management evidence | git history of `policy.yaml` + Alembic migrations on `audit_events` schema |
     """,
    ),
    (
        "for-compliance/walkthrough-script.md",
        "Walkthrough script for an auditor — what to demo, in what order.",
        """
     # Walkthrough script

     A 30-minute walkthrough for an external auditor.

     1. **Identity.** Show `/auth/me`. Switch tenant via the workspace UI; show cross-tenant read returning 404.
     2. **T0 read.** Ask the agent to price US10Y. Show the audit row.
     3. **T2 HITL.** Ask the agent to book a 50M trade. Show the gate's response envelope with verbatim rule text + JSON-pointer source. Approve in the modal; show the second audit row.
     4. **T3 deny.** Ask the agent to delete an instrument. Show the Deny + the `POLICY_VIOLATION` audit row.
     5. **T3 dual-HITL.** As a manager, request a destructive op. Approve once; state goes `AWAIT_SECOND`. Show second-approver flow refuses same actor with 403.
     6. **Audit append-only.** From psql, try `UPDATE audit_events SET tool = 'x' WHERE id = 1;` — show the trigger raising.
     7. **Eval evidence.** Open `evals/results/latest/report.html`; show the policy dimension at 100%.
     """,
    ),
    (
        "for-compliance/type-2-evidence-package.md",
        "What the SOC 2 Type 2 evidence package looks like — month by month.",
        """
     # SOC 2 Type 2 evidence package

     A Type 2 review covers a period (typically 6–12 months) and proves the controls operated effectively, not just by design. BondFoundry's monthly evidence per-control:

     - **Access controls.** Monthly `actor_portfolio_access` snapshot + diff vs prior month.
     - **Policy gate operation.** Monthly extract of `audit_events` grouped by `event_type`. `POLICY_VIOLATION` rate trend.
     - **HITL flow.** Sample of 25 `APPROVAL_REQUESTED` → `APPROVAL_RESOLVED` pairs per month with rationale text.
     - **Audit log integrity.** Monthly automated test: attempt `UPDATE audit_events`, capture trigger error. Embed in evidence pack.
     - **Continuous monitoring.** Weekly eval reports. Policy dimension must hit 100%; CI fails otherwise.
     - **Change management.** Git history of `policy.yaml` + Alembic migrations. Code review evidence per change.
     - **Backup + restore.** Quarterly restore drill in a non-prod environment. Document RPO/RTO achieved.

     v1.0 ships a CLI to bundle these automatically.
     """,
    ),
    # ---- for-cios/ --------------------------------------------------------
    (
        "for-cios/pitch-deck.md",
        "Pitch deck talking points for a CIO / head of trading audience.",
        """
     # CIO pitch deck — talking points

     **Slide 1 — the contradiction.** "Buy-side firms are under pressure to put AI agents in front of pricing, risk, and trade booking. The governance layer is what makes that safe — and every vendor keeps theirs proprietary."

     **Slide 2 — the unlock.** "BondFoundry opens the governance layer: policy gate, audit log, HITL approvals, eval harness. Build your own agent on top, self-hosted, MIT-licensed."

     **Slide 3 — what's in the box.** Engine, agent, policy package, auth library, eval harness, workspace UI. Docker compose demo runs in 60 seconds.

     **Slide 4 — controls map.** SoD, materiality routing, append-only audit, dual-HITL on destructive ops, four-dimension eval as continuous monitoring.

     **Slide 5 — pilot plan.** 30/60/90: shadow → T1 → controlled HITL. Compliance signs off after each phase.

     **Slide 6 — cost.** Self-hosted infra (Postgres + a few containers). Anthropic API consumption (variable). One eng quarter to pilot.

     **Slide 7 — what we ship next.** Bloomberg + Refinitiv adapters, FIX OMS gateway, signed releases.
     """,
    ),
    (
        "for-cios/risk-register-impact.md",
        "How BondFoundry changes the line items on your model risk register.",
        """
     # Risk register impact

     | Risk | Without BondFoundry | With BondFoundry |
     |---|---|---|
     | AI agent commits an unauthorised trade | Catastrophic; no automated control | Gate routes above-materiality to HITL; agent cannot self-confirm |
     | Audit log tampered with after the fact | Possible via direct DB access by an admin | Postgres triggers reject `UPDATE`/`DELETE` on `audit_events`; admin tampering requires a schema migration that fails code review |
     | Materiality threshold drift over time | Manual policy doc divorced from code | `policy.yaml` is the source; the gate fails loudly on drift; audit rows carry verbatim text |
     | Agent leaks MNPI across portfolios | No technical control | Multi-tenant + per-portfolio ACL; cross-tenant reads return 404 |
     | Policy change without sign-off | Email approval | `update_portfolio_policy` is T3 — manager + dual-HITL + rationale in audit log |

     Net effect: several manual KRIs migrate from "monitored" to "controlled by code with continuous monitoring evidence."
     """,
    ),
    (
        "for-cios/total-cost-of-ownership.md",
        "Total cost of ownership over 3 years vs commercial alternatives.",
        """
     # Total cost of ownership

     Indicative figures for a mid-size buy-side firm (10 traders, 50 portfolios). Adjust to your situation.

     | Cost line | Year 1 | Year 2 | Year 3 |
     |---|---|---|---|
     | Infrastructure (Postgres + 4 containers, managed K8s) | $24k | $24k | $24k |
     | Anthropic API consumption (Claude Opus, ~10k turns/month/team) | $36k | $48k | $60k |
     | Engineering — initial pilot + integration | $250k | $0 | $0 |
     | Engineering — ongoing maintenance | $80k | $80k | $80k |
     | External audit add-on for AI controls | $20k | $20k | $20k |
     | **BondFoundry total** | **$410k** | **$172k** | **$184k** |
     | Comparable proprietary AI assistant SaaS (10 seats) | $400k | $440k | $480k |

     Trade-off: BondFoundry's year-1 cost is similar; year-2+ savings come from no per-seat lock-in.
     """,
    ),
    (
        "for-cios/roi-calculator.md",
        "Simple ROI calculator inputs for justifying a BondFoundry pilot.",
        """
     # ROI calculator

     Inputs to plug in:

     - **FTE hours saved per trader per week.** Conservative pilot data suggests 2–4 hours from automating pricing/risk/scenario asks.
     - **Trader fully-loaded cost.** Use your benefits-adjusted hourly rate.
     - **HITL queue throughput.** Approvals turnaround should be <2 minutes; below that and the agent is a net friction reducer, not adder.
     - **Audit prep saving.** Automated evidence pack vs manual SQL exports per audit cycle.

     Sample math (10 traders, $250/h fully loaded, 3h/wk saved):

     - Annual saving: 10 × 3 × 50 × $250 = **$375k**
     - Year-1 BondFoundry total cost (above): $410k
     - **Payback period: ~13 months** before counting audit-prep savings and reduced policy-bypass risk.

     The bigger value is qualitative: an audit-defensible control story that previously required either ignoring AI or buying it from a vendor with a moat.
     """,
    ),
    # ---- for-engineers/ ---------------------------------------------------
    (
        "for-engineers/index.md",
        "BondFoundry for engineers — architecture, MCP design, audit log internals, fastworker operations.",
        """
     # For engineers

     - **[Architecture at a glance](architecture-at-a-glance.md)** — services, ports, identity flow.
     - **[Concurrency model](concurrency-model.md)** — async at the edges, sync in the policy gate.
     - **[MCP internals](mcp-internals.md)** — how tools + resources + identity middleware fit together.
     - **[Audit log design](audit-log-design.md)** — append-only, JSONB payloads, replay semantics.
     - **[Fastworker operations](fastworker-operations.md)** — control plane, subworkers, cron schedules, scaling.
     - **[Adding a curve provider](adding-a-curve-provider.md)** — extension points for new market data.
     - **[Adding a trade feed](adding-a-trade-feed.md)** — wiring an OMS to `create_trade`.
     - **[Database conventions](database-conventions.md)** — Decimal precision, tenant filters, FK rules.
     """,
    ),
    (
        "for-engineers/architecture-at-a-glance.md",
        "BondFoundry services, ports, and identity flow at a glance.",
        """
     # Architecture at a glance

     ```
     browser ─HTTP/SSE─▶ agent service (:9000)
                              │   Claude Agent SDK loop
                              │   X-Actor-Id: llm:<sess>
                              │   X-Tenant-Id: <tenant>
                              ▼
                      engine MCP (:8001) ────┐
                              │              │  policy gate (pure fn)
                              ▼              │  bondfoundry_policy.evaluate
                      engine REST (:8000)    │
                              │              ▼
                              └──▶ Postgres ──▶ audit_events (append-only)
                              │
                              └──▶ fastworker control plane (:6000)
                                       └──▶ subworkers (EOD, curves, scenarios)
     ```

     - **Five packages:** `policy`, `authlib`, `engine`, `agent`, `eval`.
     - **Two transport headers:** `X-Actor-Id` identifies who is acting; `X-Tenant-Id` scopes what they can see.
     - **One database:** Postgres, with a separate SQLite `agent.db` for per-session orchestration state (chat, traces, pending approvals).
     - **One LLM dependency:** the agent service calls Anthropic's API. The engine, policy, audit log, and eval harness are model-agnostic.
     """,
    ),
    (
        "for-engineers/concurrency-model.md",
        "BondFoundry's concurrency model — async edges, sync gate, MCP session pooling.",
        """
     # Concurrency model

     - **Engine REST + MCP.** Async FastAPI + async SQLAlchemy. One Uvicorn process per ASGI app; horizontal scaling via replicas.
     - **Policy gate.** Synchronous pure function. Called from async tool handlers (no I/O inside the gate, so no event-loop concern).
     - **Agent service.** Async FastAPI; `claude-agent-sdk.query` is an async generator over the chat stream.
     - **MCP client pool.** One pooled session per `(url, actor_id, tenant_id)` with an `asyncio.Lock` serialising calls. On error the session invalidates and the next call recreates it.
     - **Fastworker.** Brokerless NNG-based control plane + subworker model. Tasks run synchronously at the worker boundary; async-inside-sync via a helper that spins a fresh event loop.
     - **Audit writes.** Synchronous within the request transaction. The audit row commits with the action so a failed write rolls both back.

     There is no thread pool or shared mutable state at the engine level. The only inter-process state is Postgres + `agent.db`.
     """,
    ),
    (
        "for-engineers/extending-bondfoundry.md",
        "Where to extend BondFoundry — adding tools, providers, OMS adapters, policy clauses.",
        """
     # Extending BondFoundry

     The clean extension points:

     - **New MCP tool.** Add a function to `mcp_server/tools.py` with `@mcp.tool(name="...")`. Register its tier in `bondfoundry_policy.tiers.TOOL_TIER`. The gate enforces the rest.
     - **New MCP resource.** Add a `@mcp.resource("bondfoundry://...")` handler in `mcp_server/resources.py`.
     - **New curve provider.** Implement the `CurveProvider` protocol in `integrations/curve_providers.py`; register in the provider dict.
     - **New OMS adapter.** Wire a new T2 tool that calls your OMS through the gate. Use `create_trade`'s shape as the template.
     - **New policy clause.** Add a `PolicyReason` enum value in `bondfoundry_policy.clauses`. The gate path that triggers it returns the clause; the audit row carries the verbatim text.
     - **New eval dimension.** Add a scorer module to `bondfoundry_eval.dimensions` + register it in `_SCORERS`.

     Anything that touches the audit log schema or the policy gate's decision matrix is a major change — open an RFC.
     """,
    ),
    (
        "for-engineers/adding-a-curve-provider.md",
        "Adding a new curve provider — Bloomberg, Refinitiv, your internal CSV cube.",
        """
     # Adding a curve provider

     1. Implement the `CurveProvider` protocol (`integrations/curve_providers.py`). Three methods: `fetch_curve(currency, date)`, `available_currencies()`, `provider_name`.
     2. Register the implementation in the providers dict so `MarketDataService(source="bloomberg")` resolves it.
     3. Add credentials to `.env.example` + `documentation/reference/env-vars.md`.
     4. Add an integration test in `packages/bondfoundry_engine/tests/test_curve_providers.py` that fetches a known-good curve.
     5. If the provider needs background polling, schedule a job in `workers/schedules.py`.

     The agent picks the provider via the `source` arg on `ingest_curve`. The gate doesn't care which provider — it only sees the tool name + tier.
     """,
    ),
    (
        "for-engineers/adding-a-trade-feed.md",
        "Wiring an OMS feed into BondFoundry's create_trade tool.",
        """
     # Adding a trade feed

     Use `create_trade` as the template. Two patterns:

     ## Push (OMS sends to BondFoundry)

     OMS calls the engine REST `/api/v1/trades` (planned: REST tool). HITL routing happens automatically. The agent is informed via the audit feed.

     ## Pull (BondFoundry polls OMS)

     A fastworker job pulls new trades on a schedule and calls `create_trade` with `actor_id = engine:scheduler`. Above-materiality trades route to HITL; an operator confirms via the workspace.

     For high-volume desks, prefer push — pull introduces latency between OMS booking and HITL surface. For batch-style desks (EOD ingestion), pull is simpler.

     FIX 4.4 gateway is on the v1.0 path (M9).
     """,
    ),
    (
        "for-engineers/mcp-internals.md",
        "How BondFoundry's MCP server is wired — tools, resources, identity, gate, audit.",
        """
     # MCP internals

     The MCP server lives in `packages/bondfoundry_engine/src/bondfoundry/mcp_server/`. Five files:

     - **`server.py`** — `build_app()` constructs a `FastMCP` instance and registers tools + resources + the actor-identity middleware.
     - **`auth.py`** — Starlette middleware that pulls `X-Actor-Id` + `X-Tenant-Id` from headers into `ContextVar` instances. Dev fallback to `human:demo-user`/`demo` when `BONDFOUNDRY_ENV=dev`.
     - **`gate.py`** — adapter that resolves the actor row, builds `OpContext` + `ActorContext`, calls `bondfoundry_policy.evaluate`, and writes the matching audit row. Returns the decision; raises `PolicyViolation` on Deny.
     - **`tools.py`** — 15 `@mcp.tool(name="...")` functions. Each opens an async session, calls `enforce()`, executes, calls `record_tool_allow()`, commits.
     - **`resources.py`** — 9 read-only `@mcp.resource("bondfoundry://...")` handlers. No audit rows; reads are cheap.

     Transport: streamable-http at `/mcp` (default port 8001). Agents connect with `streamablehttp_client(url, headers={X-Actor-Id, X-Tenant-Id})`.
     """,
    ),
    (
        "for-engineers/audit-log-design.md",
        "Audit log design — schema, JSONB payloads, append-only triggers, replay.",
        """
     # Audit log design

     The `audit_events` table is the SOX-relevant book. Schema highlights:

     - **`BIGSERIAL` PK + `TIMESTAMPTZ` ts.** Ordered by time; never re-numbered.
     - **`request_payload`, `result` (JSONB).** Full input + output of the gated action. Indexed for filtering via expression indexes if needed.
     - **`rule_text`, `rule_source` (TEXT).** Verbatim policy clause + JSON-pointer source. Written on every blocked or routed action.
     - **`event_type` enum.** `TOOL_INVOKE`, `TOOL_ALLOW`, `POLICY_VIOLATION`, `APPROVAL_REQUESTED`, `APPROVAL_RESOLVED`, `T3_SECOND_APPROVAL`.
     - **`tenant_id`, `actor_id`, `portfolio_id`** indexed for the common audit-feed filters.

     Append-only enforcement:

     ```sql
     CREATE TRIGGER audit_no_update BEFORE UPDATE ON audit_events
       FOR EACH ROW EXECUTE FUNCTION audit_no_modify();
     CREATE TRIGGER audit_no_delete BEFORE DELETE ON audit_events
       FOR EACH ROW EXECUTE FUNCTION audit_no_modify();
     ```

     Schema migrations that touch these triggers must be reviewed + documented as control changes.
     """,
    ),
    (
        "for-engineers/fastworker-operations.md",
        "Running the fastworker control plane and subworkers in production.",
        """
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
     """,
    ),
    (
        "for-engineers/database-conventions.md",
        "Database conventions — Decimal precision, tenant filters, FK rules.",
        """
     # Database conventions

     - **Decimal everywhere.** `Numeric(20,4)` for money (notional, materiality), `Numeric(15,2)` for quantity, `Numeric(10,4)` for prices. Never `REAL` or `DOUBLE PRECISION` for money.
     - **Tenant filter or die.** Every domain-table read goes through `BaseRepository.scope_query(tenant_id=..., portfolio_ids=...)`. A `select(Trade)` without that wrapper is a bug.
     - **FKs to `portfolios.id`.** Trade/position/report `portfolio_id` columns FK to `portfolios.id`. Backfill orphans before adding the FK in a migration.
     - **Indexes on (tenant_id, ts DESC).** The audit + trade feed are tenant-scoped time-ordered queries; index accordingly.
     - **JSONB for opaque payloads.** Tool args, results, and envelope shapes live in JSONB. Don't try to model them relationally — they evolve.
     - **Alembic migrations are non-skippable.** Every schema change is a migration; downgrade paths are provided for the previous minor only.
     """,
    ),
]

for path, desc, body in PAGES:
    write(path, desc, body)

print(f"Wrote {len(PAGES)} documentation pages.")
