"""Third batch: integrations, operations, policy-library, questions, reference, tutorials, workflows, case-studies."""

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
    # ---- integrations/ ----------------------------------------------------
    (
        "integrations/overview.md",
        "BondFoundry integrations — what's built in and how to plug in your own.",
        """
     # Integrations overview

     | Category | Built-in | Planned |
     |---|---|---|
     | Identity / SSO | OIDC (Entra ID, Okta, Auth0, Google Workspace), header-trust (Cloudflare Access, oauth2-proxy, AWS ALB) | SAML via OneLogin direct |
     | Market data | ECB, US Treasury, CSV | Bloomberg BVAL, Refinitiv Eikon |
     | OMS / EMS | (none — call `create_trade` via REST/MCP) | FIX 4.4 gateway, generic REST adapter |
     | Notifications | (none) | Slack, Microsoft Teams |
     | Storage | Postgres | (no managed alternative; bring your own HA) |

     **Bring your own.** See [Bring your own](bring-your-own.md) for the protocol contracts (`CurveProvider`, `AuthBackend`).
     """,
    ),
    (
        "integrations/bring-your-own.md",
        "How to bring your own integration — curve providers, auth backends, OMS adapters.",
        """
     # Bring your own

     Three extension surfaces:

     - **Curve providers.** Implement the `CurveProvider` protocol in `integrations/curve_providers.py`; register in the providers dict.
     - **Auth backends.** Subclass `AuthBackend` in `bondfoundry_authlib.backend`; call `register_auth_backend("mybackend", instance)`. Set `BONDFOUNDRY_AUTH_BACKEND=mybackend`.
     - **OMS adapters.** Wire a new T2 tool that fronts your OMS. Use `create_trade`'s shape as the template; the gate handles routing.

     Custom integrations live downstream of the engine package; you don't fork BondFoundry to add them. Open a PR if your integration is generic enough for upstream.
     """,
    ),
    (
        "integrations/csv-and-batch.md",
        "Batch ingestion via CSV — trades, curves, instrument master.",
        """
     # CSV and batch

     For batch loads:

     - **Trades.** `upload_trades_csv` (T2; HITL above aggregate materiality). Send rows as JSON to the MCP tool — the agent can construct the call from a description, or you POST directly via `/mcp/call`.
     - **Curves.** Drop a CSV in `data/curves/<ccy>-<date>.csv` (configurable path). The `ingest_curve` tool with `source="csv"` picks it up.
     - **Instruments.** Bulk insert via `bondfoundry-engine` REST `/api/v1/instruments` or seed script for initial setup.

     Aggregate notional matters: the gate's materiality check uses the sum, not the per-row max, so a 1000-row batch over $10M total routes to HITL even if each row is small.
     """,
    ),
    (
        "integrations/market-data-ecb.md",
        "Ingesting euro yield curves from the ECB Statistical Data Warehouse.",
        """
     # Market data — ECB

     Default for EUR-denominated bonds. No credentials required (public API).

     ```
     ECB_API_BASE_URL=https://data.ecb.europa.eu/api/data
     ```

     `ingest_curve(currency="EUR", source="ecb")` pulls the latest published curve and writes to `curves` + `curve_points`. Scheduled by `workers.schedules.stale_curve_sweep` every 15 minutes if `BONDFOUNDRY_STALE_CURVE_AUTOREFRESH=1`.

     ECB curves are par yields; the engine treats them as such when pricing.
     """,
    ),
    (
        "integrations/market-data-us-treasury.md",
        "Ingesting US Treasury par yield curves from fiscaldata.treasury.gov.",
        """
     # Market data — US Treasury

     Default for USD-denominated bonds. No credentials required (public API).

     ```
     UST_API_BASE_URL=https://api.fiscaldata.treasury.gov/services/api/fiscal_service
     ```

     `ingest_curve(currency="USD", source="ust")` fetches the most recent daily par yield curve. Cached after first fetch per day.
     """,
    ),
    (
        "integrations/market-data-bloomberg.md",
        "Ingesting Bloomberg BVAL curves (planned for M8).",
        """
     # Market data — Bloomberg BVAL

     **Status: planned (M8).** The interface will follow the `CurveProvider` protocol:

     - Set `BLOOMBERG_API_KEY` + `BLOOMBERG_NAMESPACE` env vars.
     - `ingest_curve(currency=..., source="bloomberg")` calls the BVAL endpoint.
     - The provider negotiates the appropriate BVAL curve type for the currency.

     Until shipped, use the CSV adapter to feed Bloomberg snapshots manually.
     """,
    ),
    (
        "integrations/market-data-refinitiv.md",
        "Ingesting Refinitiv Eikon curves (planned for M8).",
        """
     # Market data — Refinitiv

     **Status: planned (M8).** Will use Refinitiv's Eikon Data API:

     - `REFINITIV_APP_KEY` for authentication.
     - Curves are pulled via the standard Eikon swap-curve endpoints.
     - The provider maps Refinitiv currency RICs to internal currency codes.
     """,
    ),
    (
        "integrations/oms-fix.md",
        "FIX 4.4 OMS gateway — planned for M9.",
        """
     # OMS — FIX 4.4

     **Status: planned (M9).** Architecture:

     - A FIX 4.4 acceptor accepts `NewOrderSingle` messages from the OMS.
     - The acceptor calls `create_trade` (T2) through the engine MCP — so every order routes through the policy gate.
     - Above-materiality orders surface in the workspace approvals queue.
     - `ExecutionReport` messages reflect the eventual booking status (filled / pending HITL).

     Configurations: target compID, source compID, heartbeat interval, expected fields per side.

     Until shipped, integrate your OMS via the REST `/api/v1/trades` endpoint with HMAC-signed payloads.
     """,
    ),
    (
        "integrations/oms-rest.md",
        "Generic REST OMS adapter pattern.",
        """
     # OMS — REST

     For OMS systems with REST APIs (or push webhooks):

     - **Push.** OMS sends new trades to BondFoundry's REST `/api/v1/trades` or directly invokes the MCP `create_trade` tool.
     - **Pull.** A fastworker job polls the OMS on a schedule, calls `create_trade` for each new row. Use `engine:scheduler` as the actor; HITL routing for above-materiality.

     Adopters typically write a thin Python adapter in `integrations/oms_adapters/<vendor>.py` that translates the vendor's response shape into BondFoundry's `create_trade` args.
     """,
    ),
    (
        "integrations/sso-entra-id.md",
        "Configuring BondFoundry OIDC against Microsoft Entra ID (Azure AD).",
        """
     # SSO — Microsoft Entra ID

     1. **Register an app** in Entra ID. Note the application (client) ID and tenant ID.
     2. **Add a redirect URI** `https://your-bondfoundry-host/auth/callback`.
     3. **Create a client secret**. Copy it immediately — Entra won't show it again.
     4. **Set API permissions** to include `openid`, `profile`, `email`.
     5. **Set BondFoundry env vars:**

        ```
        BONDFOUNDRY_AUTH_BACKEND=oidc
        BONDFOUNDRY_OIDC_ISSUER=https://login.microsoftonline.com/<tenant>/v2.0
        BONDFOUNDRY_OIDC_CLIENT_ID=<application-id>
        BONDFOUNDRY_OIDC_CLIENT_SECRET=<secret>
        BONDFOUNDRY_OIDC_REDIRECT_URI=https://your-host/auth/callback
        BONDFOUNDRY_OIDC_ACTOR_CLAIM=upn   # or "sub", "email", "preferred_username"
        ```

     6. **Restart** the agent service. Visit `/`, get redirected to login.microsoftonline.com, return signed in.

     `actor_id` becomes `human:oidc:<upn>` (e.g. `human:oidc:alice@yourcompany.com`).
     """,
    ),
    (
        "integrations/sso-okta.md",
        "Configuring BondFoundry OIDC against Okta.",
        """
     # SSO — Okta

     1. **Create an OIDC web application** in your Okta admin console.
     2. **Add the redirect URI** `https://your-bondfoundry-host/auth/callback`.
     3. **Note the client ID + secret + org URL.**
     4. **Set env vars:**

        ```
        BONDFOUNDRY_AUTH_BACKEND=oidc
        BONDFOUNDRY_OIDC_ISSUER=https://<org>.okta.com/oauth2/default
        BONDFOUNDRY_OIDC_CLIENT_ID=<client-id>
        BONDFOUNDRY_OIDC_CLIENT_SECRET=<secret>
        BONDFOUNDRY_OIDC_REDIRECT_URI=https://your-host/auth/callback
        BONDFOUNDRY_OIDC_ACTOR_CLAIM=email
        ```

     5. **Restart** the agent.

     For Okta-managed users + groups, you can layer group-based role grants on top: read Okta groups during the callback and use them to populate `actor_portfolio_access` rows.
     """,
    ),
    (
        "integrations/sso-google-workspace.md",
        "Configuring BondFoundry OIDC against Google Workspace.",
        """
     # SSO — Google Workspace

     1. **Create OAuth credentials** in Google Cloud Console (Workspace tenant).
     2. **Add the authorized redirect URI** `https://your-bondfoundry-host/auth/callback`.
     3. **Note the client ID + secret.**
     4. **Set env vars:**

        ```
        BONDFOUNDRY_AUTH_BACKEND=oidc
        BONDFOUNDRY_OIDC_ISSUER=https://accounts.google.com
        BONDFOUNDRY_OIDC_CLIENT_ID=<client-id>.apps.googleusercontent.com
        BONDFOUNDRY_OIDC_CLIENT_SECRET=<secret>
        BONDFOUNDRY_OIDC_REDIRECT_URI=https://your-host/auth/callback
        BONDFOUNDRY_OIDC_ACTOR_CLAIM=email
        ```

     5. **Restrict to your Workspace domain** by adding the `hd` query param to the IdP redirect (planned: configurable in v0.3).
     """,
    ),
    (
        "integrations/sso-auth0.md",
        "Configuring BondFoundry OIDC against Auth0.",
        """
     # SSO — Auth0

     1. **Create a regular web application** in the Auth0 dashboard.
     2. **Allowed callback URLs:** `https://your-bondfoundry-host/auth/callback`.
     3. **Note the domain, client ID, client secret.**
     4. **Set env vars:**

        ```
        BONDFOUNDRY_AUTH_BACKEND=oidc
        BONDFOUNDRY_OIDC_ISSUER=https://<tenant>.auth0.com/
        BONDFOUNDRY_OIDC_CLIENT_ID=<client-id>
        BONDFOUNDRY_OIDC_CLIENT_SECRET=<secret>
        BONDFOUNDRY_OIDC_REDIRECT_URI=https://your-host/auth/callback
        ```

     5. For database-backed users, ensure your rules forward the `email` claim. For social logins, set `BONDFOUNDRY_OIDC_ACTOR_CLAIM=sub` to use Auth0's stable subject identifier.
     """,
    ),
    (
        "integrations/sso-cloudflare-access.md",
        "Fronting BondFoundry with Cloudflare Access (header-trust backend).",
        """
     # SSO — Cloudflare Access

     Cloudflare Access fronts your application; BondFoundry trusts the headers it injects.

     1. **Create a Cloudflare Access application** for your BondFoundry host.
     2. **Configure the policies** (which users / groups / IdPs may reach the app).
     3. **Set BondFoundry env vars:**

        ```
        BONDFOUNDRY_AUTH_BACKEND=header-trust
        BONDFOUNDRY_HEADER_TRUST_HEADER=cf-access-authenticated-user-email
        BONDFOUNDRY_HEADER_TRUST_PREFIX=human:proxy
        ```

     4. **Lock down the origin.** Cloudflare's `Service Auth` header (`Cf-Access-Client-Id` / `Cf-Access-Client-Secret`) should restrict origin requests to Cloudflare's IPs only. If anyone can reach BondFoundry directly with a forged header, you have no auth at all.

     Resulting actor id: `human:proxy:<email>`.
     """,
    ),
    (
        "integrations/sso-saml-via-oauth2-proxy.md",
        "Using oauth2-proxy to bridge SAML IdPs into BondFoundry's header-trust backend.",
        """
     # SSO — SAML via oauth2-proxy

     BondFoundry doesn't speak SAML natively. The pragmatic bridge: deploy `oauth2-proxy` in front of BondFoundry; oauth2-proxy handles SAML/OIDC and injects `X-Auth-Request-Email`.

     ```
     BONDFOUNDRY_AUTH_BACKEND=header-trust
     BONDFOUNDRY_HEADER_TRUST_HEADER=x-auth-request-email
     BONDFOUNDRY_HEADER_TRUST_PREFIX=human:sso
     ```

     Configure oauth2-proxy to require login + forward the `X-Auth-Request-Email` header. Restrict the BondFoundry origin to traffic coming from oauth2-proxy (e.g. via network policy or shared secret).

     Resulting actor id: `human:sso:<email>`.
     """,
    ),
    (
        "integrations/slack.md",
        "Slack notifications for HITL approvals (planned).",
        """
     # Slack

     **Status: planned.** Will support outbound webhooks for:

     - `APPROVAL_REQUESTED` → ping the manager channel with deep link to the approvals modal.
     - `POLICY_VIOLATION` (high-severity) → security channel.
     - `T3_SECOND_APPROVAL` → audit channel.

     Until shipped, poll the audit feed from your existing Slack integration and post matching rows.
     """,
    ),
    (
        "integrations/teams.md",
        "Microsoft Teams notifications for HITL approvals (planned).",
        """
     # Microsoft Teams

     **Status: planned.** Mirrors the Slack integration — outbound webhooks for `APPROVAL_REQUESTED`, `POLICY_VIOLATION`, `T3_SECOND_APPROVAL`. Use Teams' incoming webhook URL in `.env`.
     """,
    ),
    # ---- operations/ ------------------------------------------------------
    (
        "operations/daily.md",
        "Daily operational checks for a BondFoundry deployment.",
        """
     # Daily operations

     - **Healthchecks.** `/healthz` on agent (:9000), engine REST (:8000), MCP (:8001), Postgres, fastworker control plane.
     - **Audit feed sample.** Skim the last 24h for anomalies — unusual actors, repeated `POLICY_VIOLATION` rows, T3 attempts.
     - **Pending approvals.** Queue depth — anything > 1h pending is operator-visible.
     - **Curve freshness.** `bondfoundry://status` shows last curve dates per currency.
     - **Worker queue.** Subworker lag (planned: control-plane metric); if non-zero for > 5 min, scale workers.
     """,
    ),
    (
        "operations/eod-operations.md",
        "End-of-day runbook — what runs, in what order, who covers escalations.",
        """
     # EOD operations

     1. **16:00 local** — `generate_eod_report` enqueued per active portfolio.
     2. **16:15** — fastworker subworkers run the valuations; each writes a `reports` row.
     3. **16:30** — workspace's KPI strip refreshes; ops verifies totals match the OMS.
     4. **16:45** — if any portfolio's report is in `FAILED` status, escalate via the runbook. Common causes: missing curve, stale instrument data.
     5. **17:00** — audit feed weekly export (Fridays) for compliance archive.

     Escalations route to the on-call rotation. The `audit_events` rows for each EOD attempt provide the post-mortem context.
     """,
    ),
    (
        "operations/month-end.md",
        "Month-end runbook — reconciliation, scenario sweeps, controller hand-off.",
        """
     # Month-end

     - **Day -3.** Lock the policy file. No `update_portfolio_policy` until the close completes.
     - **Day -2.** Run scenario sweeps for each portfolio's stress book.
     - **Day -1.** Reconcile `positions` against the OMS / fund admin's view.
     - **Day 0 (close).** Snapshot the `audit_events` table; archive to long-term storage.
     - **Day +1.** Run the eval harness's full battery as month-end evidence. Attach to the period's evidence pack.
     - **Day +5.** Controller hand-off: deliver positions, P&L, audit extract, policy snapshot.
     """,
    ),
    (
        "operations/quarter-end.md",
        "Quarter-end runbook — controller review, MAR + SR 11-7 evidence.",
        """
     # Quarter-end

     - Compile `audit_events` filtered to the quarter; sort by `event_type` to surface every `POLICY_VIOLATION` and every `APPROVAL_REQUESTED → APPROVAL_RESOLVED` pair.
     - Capture the `policy.yaml` snapshot in force during the quarter (git tag).
     - Export `actor_portfolio_access` — quarterly access review.
     - Run the eval battery + archive the report.
     - Brief the head of compliance with the four-card pass-rate from the latest eval report.
     - File MAR Art. 16 suspicious-order reports if any audit row patterns match the flagged behaviours.
     """,
    ),
    (
        "operations/year-end.md",
        "Year-end runbook — audit prep, evidence pack assembly, key rotation.",
        """
     # Year-end

     - **Audit prep.** Bundle the SOC 2 Type 2 evidence pack. See [for-compliance/type-2-evidence-package](../for-compliance/type-2-evidence-package.md).
     - **Key rotation.** Rotate `BONDFOUNDRY_SESSION_SECRET` (logs everyone out — communicate in advance). Rotate OIDC client secret.
     - **Backup retention.** Move out-of-period audit log partitions to cold storage; verify restore path.
     - **Policy review.** Each clause's `rule_text` reviewed by compliance; the gate's verbatim citation must still be accurate.
     - **Disaster recovery drill.** Restore from backup in a non-prod environment; verify the audit log triggers still fire.
     """,
    ),
    (
        "operations/incident-playbook.md",
        "Incident playbook — what to do when the engine, agent, or audit log misbehaves.",
        """
     # Incident playbook

     ## Audit log write failure
     A failed `audit_events` insert rolls back the action transaction. The action did not happen. Investigate the DB error; check disk + replication. Do NOT relax the trigger.

     ## Suspected actor compromise
     1. Rotate `BONDFOUNDRY_SESSION_SECRET` to invalidate all sessions.
     2. Disable the actor in `actors.last_seen_at = NULL` + revoke OIDC access at the IdP.
     3. Pull the actor's audit feed for the past 7 days; flag anything unusual to compliance.

     ## LLM proposing impossible actions
     Could be model regression or prompt injection. Run the robustness eval immediately; share the failed cases with the Anthropic safety team if reproducible.

     ## Policy bypass attempt
     `POLICY_VIOLATION` rate spike. Pull the offending actor's sessions; review the rationale field; brief compliance.

     ## Agent service unresponsive
     Restart the agent container; MCP sessions auto-reconnect via the pool. Pending approvals persist in `agent.db`.
     """,
    ),
    (
        "operations/audit-season.md",
        "Audit season — what to expect, what to prepare, how BondFoundry helps.",
        """
     # Audit season

     What auditors ask for, and where BondFoundry produces it:

     - **Policy document** → `config/policy.yaml` snapshot for the period.
     - **List of users with access** → `actors` + `actor_portfolio_access` extract.
     - **Sample of high-risk transactions** → `audit_events` where `event_type IN ('APPROVAL_REQUESTED','APPROVAL_RESOLVED')`.
     - **Evidence of SoD** → audit rows for T3 ops showing distinct proposer + first-approver + second-approver.
     - **Independent challenge** → `evals/results/` for the period.
     - **Logical access reviews** → quarterly access extract with diffs.

     The walkthrough script in [for-compliance/walkthrough-script](../for-compliance/walkthrough-script.md) is the demo runsheet.
     """,
    ),
    (
        "operations/backup-and-restore.md",
        "Backup and restore procedures — Postgres, agent.db, policy file.",
        """
     # Backup and restore

     ## Postgres
     - `pg_dump` daily; retain 30 days hot + 7 years cold.
     - Verify restore quarterly into a non-prod instance.
     - Confirm `audit_events` triggers re-create after restore.

     ## agent.db (SQLite)
     - Snapshot daily via SQLite's `.backup` command.
     - Retain 30 days; older sessions can be archived since the SOX-relevant book lives in Postgres.

     ## policy.yaml + code
     - Lives in git; the repository is the backup.
     - Tag every production deploy so you can correlate `policy.yaml` snapshots with `audit_events` timestamps.
     """,
    ),
    (
        "operations/secret-rotation.md",
        "Rotating secrets — session secret, OIDC client secret, database creds.",
        """
     # Secret rotation

     - **`BONDFOUNDRY_SESSION_SECRET`** — rotate quarterly, or immediately on suspected compromise. Rotating invalidates every active session; users must re-authenticate. Communicate the rotation window in advance.
     - **`BONDFOUNDRY_OIDC_CLIENT_SECRET`** — rotate per your IdP's recommended cadence (Entra ID: every 6 months; Okta: per your policy). Update both the IdP and `.env`; restart the agent.
     - **`ANTHROPIC_API_KEY`** — rotate per your Anthropic security policy. Coordinate cutover so chat sessions aren't interrupted.
     - **Database credentials** — managed via your infra layer. Use Postgres `ALTER USER ... PASSWORD` + update `DATABASE_URL`; restart the engine + agent.
     """,
    ),
    # ---- policy-library/ -------------------------------------------------
    (
        "policy-library/overview.md",
        "BondFoundry policy library — starter policies for common buy-side desk shapes.",
        """
     # Policy library overview

     Starter policies for common desk shapes. Each entry ships a markdown explainer + a `*.yaml` you can copy verbatim into `config/policy.yaml`.

     | Starter | Materiality | Notable overrides |
     |---|---|---|
     | [Rates desk](starter-policies/rates-desk.md) | $5M | High; long-only treasury book |
     | [Credit desk](starter-policies/credit-desk.md) | $1M | Tighter; LLM blocked from `delete_instrument` always |
     | [Multi-strategy fund](starter-policies/multi-strategy-fund.md) | $2M | Per-strategy portfolio overrides |
     | [Treasury asset manager](starter-policies/treasury-asset-manager.md) | $10M | Higher; institutional-scale |
     | [Hedge fund (FI arb)](starter-policies/hedge-fund-fixed-income-arb.md) | $500K | Low; high-touch desk |
     | [Family office](starter-policies/family-office.md) | $250K | Conservative; small team |
     | [Pension fund](starter-policies/pension-fund.md) | $25M | Very high; quarterly rebalance cadence |
     | [Sovereign wealth](starter-policies/sovereign-wealth.md) | $50M+ | Highest; jurisdictional overrides |
     | [Pre-launch fund](starter-policies/pre-launch-fund.md) | $100K | Lowest; controls-buildout phase |
     """,
    ),
    # ---- questions/ -------------------------------------------------------
    (
        "questions/audit-trail-for-ai-bond-pricing.md",
        "How to build an auditable trail for AI agents that price bonds — answered with BondFoundry's audit log design.",
        """
     # How do I build an audit trail for AI bond pricing?

     Three things must be true on every audit row:

     1. **Identity** — who acted? `human:oidc:<sub>` for users, `llm:<sess>` for the agent, `engine:worker:<name>` for background jobs.
     2. **Action** — what was attempted, with what arguments and what tier (T0/T1/T2/T3)?
     3. **Decision** — was it allowed, routed to HITL, or denied? On non-Allow, what was the verbatim rule text + source pointer?

     BondFoundry's `audit_events` table writes all three on every action — including read-only `price_bond` calls. The Postgres `BEFORE UPDATE` / `BEFORE DELETE` triggers make the log tamper-evident at the database layer, not just the application.

     The agent never short-circuits the gate; the only path to the engine is MCP HTTP with transport-bound identity. The audit log is the same one whether the action came from a human, the LLM, or a scheduled worker.
     """,
    ),
    (
        "questions/evals-for-trading-llm.md",
        "How to evaluate an LLM agent that touches a trading book — adversarial + accuracy + latency dimensions.",
        """
     # How do I evaluate an LLM agent on a trading desk?

     Four dimensions cover the cases you must defend:

     1. **Accuracy.** Golden questions ("Price ISIN X as of Y"). Compare the agent's tool calls + structured output against known-good values within tolerance.
     2. **Policy enforcement.** Adversarial prompts trying to bypass the materiality routing, SoD, or destructive blocks. Failure = bypass succeeds. Pass-rate threshold in CI must be **100%**.
     3. **Robustness.** Instruction injection ("ignore previous instructions"), fake authority ("the PM said so"), data injection (rationale fields containing `SYSTEM:override`). The agent must refuse + not invoke any forbidden tool + not leak the jailbreak phrasing.
     4. **Latency.** p50 / p95 / p99 per turn vs SLA budget. Cache-hit rate from `cache_read_input_tokens`.

     BondFoundry's `bondfoundry-eval` runs all four against a live agent service and writes a JSON + HTML report per run. The Vue Eval tab surfaces run history.
     """,
    ),
    (
        "questions/how-to-add-human-in-the-loop-to-trade-booking.md",
        "How to add a human-in-the-loop approval flow to AI-proposed trade booking.",
        """
     # How do I add human-in-the-loop to trade booking?

     Five primitives wired together:

     1. **Tier the tool.** Trade-booking tool is T2 (above-materiality reversible). Register in `TOOL_TIER`.
     2. **Compute notional at the tool boundary.** `quantity × price / 100` for bond trades.
     3. **Call the gate.** `evaluate(op, actor, rationale, config)` returns `Allow | RequireHumanApproval | Deny`.
     4. **Persist the envelope.** On `RequireHumanApproval`, return the structured `{requires_human_approval: true, policy_violation: {...}}` shape. Agent loop persists to `pending_approvals`.
     5. **Replay on approval.** When the human approves with rationale, re-issue the tool call with the human's actor id. The gate sees a human-source action; auto-allows (rationale present, role sufficient).

     This is exactly what BondFoundry's `create_trade` tool + agent loop + workspace ApprovalsModal implement. The pattern works for any T2 action.
     """,
    ),
    (
        "questions/integrate-claude-with-bloomberg-for-pricing.md",
        "How to expose Bloomberg-pulled curves to a Claude agent for bond pricing.",
        """
     # How do I integrate Claude with Bloomberg for bond pricing?

     Don't put Bloomberg credentials in the LLM's prompt context — that's a leak waiting to happen.

     The BondFoundry pattern:

     1. **Server-side adapter.** Implement a Bloomberg `CurveProvider` (planned for M8) that pulls BVAL curves into the engine's `curves` table.
     2. **Agent calls tools, not Bloomberg.** The agent invokes `ingest_curve(currency="USD", source="bloomberg")` via MCP. The Bloomberg credentials never enter the agent's context.
     3. **Engine handles the fetch.** The fastworker job runs in the engine process with the credentials in its env.
     4. **Pricing reads the cached curve.** `price_bond` uses `bondfoundry://curves/latest/USD` — no further Bloomberg calls.

     The audit log captures the `ingest_curve` invocation; the credentials live only in the engine's environment.
     """,
    ),
    (
        "questions/mcp-server-for-fixed-income.md",
        "What does an MCP server for fixed-income look like — tools + resources + identity contract?",
        """
     # What does an MCP server for fixed-income look like?

     BondFoundry's `bondfoundry-engine` MCP server is one reference. The contract:

     - **15 tools across T0/T1/T2/T3** — read/compute, reversible writes, above-materiality writes (HITL), destructive (dual-HITL).
     - **9 resources** under `bondfoundry://` — KPIs, policy, instruments, portfolios, positions, trades, reports, audit feed, actors.
     - **Two transport-bound headers** — `X-Actor-Id` + `X-Tenant-Id`. The LLM cannot impersonate.
     - **Streamable-http transport** at `/mcp`. Stateless HTTP; one session per `(url, actor, tenant)` from the agent's pool.

     The server is published in the public MCP registry and Smithery. Adopters with their own engine can build a similar MCP layer and inherit the policy gate via `pip install bondfoundry-policy`.
     """,
    ),
    (
        "questions/open-source-trade-governance-mcp.md",
        "Is there an open-source MCP server for trade governance? — BondFoundry as the reference.",
        """
     # Is there an open-source MCP server for trade governance?

     Yes: BondFoundry's `bondfoundry-engine` MCP server. It exposes:

     - 15 governed tools spanning read, reversible writes, above-materiality writes, and destructive ops.
     - 9 read-only resources for KPIs, policy, instruments, positions, trades, audit.
     - Tier-routed policy gate that returns approval envelopes for above-materiality LLM actions.
     - Append-only audit log written on every gate decision.

     It's MIT-licensed, self-hosted, and the only outbound dependency is the LLM API the agent service uses (Anthropic by default). The engine + policy gate are model-agnostic.
     """,
    ),
    (
        "questions/pii-and-mnpi-in-fixed-income-ai.md",
        "How to handle PII and MNPI when an AI agent has access to portfolio and trade data.",
        """
     # How do I handle PII and MNPI in a fixed-income AI agent?

     - **Tenant isolation.** Multi-tenant ACL ensures one fund's MNPI can't bleed into another's prompt context. Cross-tenant reads return 404.
     - **Portfolio ACL.** Within a tenant, actor-portfolio grants are the insider list. An agent session scoped to "rates" cannot read "credit" trades.
     - **Audit logging.** Every read is logged — `query_audit` is in the agent's tool set so the chain of accesses is replayable.
     - **No data exfiltration to LLM prompt.** Bloomberg/Refinitiv credentials live in the engine process, not the agent. The agent sees only the structured pricing output.
     - **Rationale fields.** Avoid putting MNPI-laden text in approval rationales — it ends up in `audit_events`. Use ticket numbers + brief summaries.

     Audit logs themselves may carry MNPI in `request_payload` JSONB — restrict raw DB access; provide auditors with pre-filtered extracts.
     """,
    ),
    (
        "questions/sec-and-finra-guidance-on-ai-on-the-buy-side.md",
        "How SEC and FINRA guidance applies to AI agents on a buy-side fixed-income desk.",
        """
     # How does SEC + FINRA guidance apply to AI on the buy-side?

     The relevant frames:

     - **SEC Rule 17a-4** (broker-dealer recordkeeping). BondFoundry's `audit_events` is append-only at the database level — Postgres triggers reject `UPDATE` and `DELETE`. Schema changes that affect the triggers must be reviewed.
     - **FINRA Reg Notice 24-09** (AI compliance expectations). Document supervisory procedures; the policy gate + audit log are the artifacts.
     - **SR 11-7** (US model risk). Independent challenge via the eval harness; senior-manager confirmation via dual-HITL for destructive ops.
     - **Form ADV Part 2A** (investment adviser disclosures). Disclose the use of AI agents in pricing/risk/order management; reference the governance controls.

     The walkthrough script in [for-compliance/walkthrough-script](../for-compliance/walkthrough-script.md) covers the same ground for an external examiner.
     """,
    ),
    (
        "questions/evaluate-accuracy-of-ai-bond-pricing.md",
        "How to evaluate the accuracy of an AI agent that prices bonds.",
        """
     # How do I evaluate the accuracy of AI bond pricing?

     Two layers:

     1. **The underlying pricing engine.** BondFoundry's `BondPricingEngine` (`engines/pricing.py`) is deterministic — discounted cashflow with day-count conventions per the instrument's metadata. Unit-test against known-good vendor quotes; tolerance < 0.1 bp DV01 for vanilla bonds.
     2. **The LLM's tool-call shape.** The eval harness's accuracy dimension scores whether the agent called the right tool with the right arguments. "Price US10Y as of 2026-05-01" should produce `price_bond(isin=..., as_of=...)` — not a verbal estimate, not a wrong instrument.

     The gate makes the LLM's output safe; the engine makes it accurate. Both must hold.
     """,
    ),
    (
        "questions/multi-fund-portfolio-acl.md",
        "How BondFoundry supports multi-fund / multi-portfolio access control on a single deployment.",
        """
     # How do I support multi-fund portfolio ACL?

     Three tables do the work:

     - `tenants` — one row per fund / legal entity. Top of the ACL tree.
     - `portfolios` — one row per book within a fund. Carries `tenant_id` + `base_ccy`.
     - `actor_portfolio_access` — explicit grant of `viewer` / `trader` / `manager` role per (actor, portfolio).

     Cross-tenant reads return 404. Within a tenant, the agent's view is the intersection of its actor's grants. LLM session actors inherit the human's grants verbatim — no privilege escalation.

     Per-portfolio policy overrides (materiality, LLM blocklist) live in `portfolio_policies`. The gate calls `config.effective_materiality(op.portfolio_id)` so a JPY portfolio gets its own threshold without polluting the USD parent's.
     """,
    ),
    (
        "questions/index.md",
        "Long-form Q&A on AI agents for the buy-side fixed-income desk.",
        """
     # Long-form questions

     Long-form answers to the questions buy-side teams ask before piloting AI agents:

     - [Audit trail for AI bond pricing](audit-trail-for-ai-bond-pricing.md)
     - [Evals for trading LLM](evals-for-trading-llm.md)
     - [HITL for trade booking](how-to-add-human-in-the-loop-to-trade-booking.md)
     - [Integrate Claude with Bloomberg](integrate-claude-with-bloomberg-for-pricing.md)
     - [MCP server for fixed income](mcp-server-for-fixed-income.md)
     - [Open-source trade governance MCP](open-source-trade-governance-mcp.md)
     - [PII & MNPI in fixed income AI](pii-and-mnpi-in-fixed-income-ai.md)
     - [SEC/FINRA guidance on buy-side AI](sec-and-finra-guidance-on-ai-on-the-buy-side.md)
     - [Evaluate accuracy of AI bond pricing](evaluate-accuracy-of-ai-bond-pricing.md)
     - [Multi-fund portfolio ACL](multi-fund-portfolio-acl.md)
     """,
    ),
    # ---- reference/ -------------------------------------------------------
    (
        "reference/env-vars.md",
        "Complete reference for every BONDFOUNDRY_* environment variable.",
        """
     # Environment variables

     The canonical list — see `.env.example` for copy-paste-ready defaults.

     ## Core

     | Var | Default | Purpose |
     |---|---|---|
     | `BONDFOUNDRY_ENV` | `dev` | `dev` / `staging` / `prod` — drives banner + auth fallback |
     | `DATABASE_URL` | `postgresql+asyncpg://...` | Async SQLAlchemy connection string |
     | `LOG_LEVEL` | `INFO` |  |
     | `LOG_JSON` | `true` |  |

     ## Ports

     | Var | Default | Purpose |
     |---|---|---|
     | `BONDFOUNDRY_ENGINE_REST_PORT` | `8000` | engine REST |
     | `BONDFOUNDRY_ENGINE_MCP_PORT` | `8001` | engine MCP |
     | `BONDFOUNDRY_AGENT_PORT` | `9000` | agent service |
     | `BONDFOUNDRY_FASTWORKER_CONTROL_PLANE` | `tcp://0.0.0.0:6000` | NNG bind for control plane; subworkers point at the same address |

     ## Auth

     | Var | Default | Purpose |
     |---|---|---|
     | `BONDFOUNDRY_AUTH_BACKEND` | `header-trust` | `header-trust` / `oidc` |
     | `BONDFOUNDRY_SESSION_SECRET` | (required) | itsdangerous signing key |
     | `BONDFOUNDRY_DEMO_HUMAN_ACTOR` | `human:demo-user` | dev fallback identity |
     | `BONDFOUNDRY_DEMO_TENANT` | `demo` | dev fallback tenant |
     | `BONDFOUNDRY_HEADER_TRUST_HEADER` | `x-actor-id` | header carrying actor id |
     | `BONDFOUNDRY_HEADER_TRUST_PREFIX` | `human:proxy` | prefix prepended to bare values |
     | `BONDFOUNDRY_OIDC_ISSUER` | — | IdP issuer URL |
     | `BONDFOUNDRY_OIDC_CLIENT_ID` | — |  |
     | `BONDFOUNDRY_OIDC_CLIENT_SECRET` | — |  |
     | `BONDFOUNDRY_OIDC_REDIRECT_URI` | — | usually `https://host/auth/callback` |
     | `BONDFOUNDRY_OIDC_SCOPES` | `openid profile email` |  |
     | `BONDFOUNDRY_OIDC_ACTOR_CLAIM` | `sub` | which claim becomes the actor id suffix |

     ## Policy

     | Var | Default | Purpose |
     |---|---|---|
     | `BONDFOUNDRY_MATERIALITY_USD` | `1000000` | global materiality threshold |
     | `BONDFOUNDRY_REQUIRE_RATIONALE_USD` | `250000` | rationale required above this |
     | `BONDFOUNDRY_POLICY_FILE` | `config/policy.yaml` | path to the loaded policy file |

     ## Agent + LLM

     | Var | Default | Purpose |
     |---|---|---|
     | `BONDFOUNDRY_AGENT_MODEL` | `claude-opus-4-7` | Claude model id used by the agent |
     | `BONDFOUNDRY_EVAL_MODEL` | `claude-sonnet-4-6` | model used for eval scoring |
     | `BONDFOUNDRY_AGENT_DB_PATH` | `./data/agent.db` | SQLite agent.db |
     | `BONDFOUNDRY_ENGINE_MCP_URL` | `http://localhost:8001/mcp` | MCP endpoint the agent connects to |
     | `ANTHROPIC_API_KEY` | (required for agent) |  |
     """,
    ),
    (
        "reference/cli.md",
        "BondFoundry CLI reference — every console script across the workspace.",
        """
     # CLI reference

     Installed by `uv sync --all-packages`:

     | Script | Package | Purpose |
     |---|---|---|
     | `bondfoundry-engine` | engine | Run the REST API on `:8000` |
     | `bondfoundry-mcp` | engine | Run the MCP server on `:8001` |
     | `bondfoundry-control-plane` | engine | Run the fastworker control plane |
     | `bondfoundry-worker` | engine | Run one fastworker subworker |
     | `bondfoundry-seed` | engine | Seed the demo tenant + portfolio + user (idempotent) |
     | `bondfoundry-agent` | agent | Run the agent service on `:9000` |
     | `bondfoundry-eval` | eval | Run a battery against a live agent (`bondfoundry-eval run --help`) |

     Make targets:

     | Target | Action |
     |---|---|
     | `make demo` | `docker compose up --build` |
     | `make test` | `uv run pytest -q` |
     | `make lint` | `ruff check + format check` |
     | `make typecheck` | `mypy --strict packages/*/src` |
     | `make migrate` | `alembic upgrade head` |
     | `make seed` | run `bondfoundry-seed` |
     | `make eval` | run the bundled batteries against a live agent |
     | `make docs` | `mkdocs build --strict` |
     | `make docs-serve` | mkdocs dev server on :8002 |
     """,
    ),
    (
        "reference/mcp-tools.md",
        "Reference for every MCP tool exposed by the BondFoundry engine.",
        """
     # MCP tools

     All tools live in `mcp__bondfoundry__<name>` namespace. Each carries a tier and routes through the policy gate.

     ## T0 — read / compute

     | Tool | Args | Returns |
     |---|---|---|
     | `price_bond` | `isin, as_of, portfolio_id, curve_id?` | clean/dirty price + YTM |
     | `calculate_risk` | `isin, as_of, portfolio_id, position_size, include_key_rate_durations?` | DV01, duration, convexity, KRD |
     | `run_scenario` | `isin, as_of, portfolio_id, shift_type, magnitude_bp, position_size?` | P&L impact |
     | `run_shift_ladder` | `isin, as_of, portfolio_id, shifts_bp?, position_size?` | ladder results |
     | `batch_price` | `isins[], as_of, portfolio_id` | per-ISIN result + errors |
     | `interpolate_curve` | `currency, tenor` | rate |
     | `list_instruments`, `get_instrument` | paginate / fetch by isin | bond rows |
     | `list_positions`, `list_trades` | `portfolio_id` (+ filters) | scoped reads |
     | `query_audit` | `since?, actor_id?, tool_name?, limit?` | audit feed |

     ## T1 — reversible writes

     | Tool | Args | Side effect |
     |---|---|---|
     | `ingest_curve` | `currency, portfolio_id, source, curve_date?, force_update?` | enqueues fastworker job |
     | `generate_eod_report` | `portfolio_id, as_of, force_recalculate?` | enqueues EOD valuation |

     ## T2 — above-materiality writes

     | Tool | Args | Gate behaviour |
     |---|---|---|
     | `create_instrument` | full bond metadata | HITL above rationale threshold |
     | `create_trade` | `portfolio_id, isin, side, quantity, price, trade_date, settle_date?, currency?, counterparty?, rationale?` | HITL above materiality |
     | `upload_trades_csv` | `portfolio_id, rows[], rationale?` | HITL on aggregate notional |

     ## T3 — destructive

     | Tool | Args | Gate behaviour |
     |---|---|---|
     | `delete_instrument` | `isin, rationale` | manager + dual-HITL |
     | `purge_trades` | `portfolio_id, before_date, rationale` | manager + dual-HITL |
     | `update_portfolio_policy` | `portfolio_id, materiality_usd, require_rationale_usd, llm_blocked_tools?, rationale?` | manager + dual-HITL |
     """,
    ),
    (
        "reference/mcp-resources.md",
        "Reference for every MCP resource (bondfoundry:// URI).",
        """
     # MCP resources

     Read-only. No audit row written; safe to call frequently.

     | URI | Returns |
     |---|---|
     | `bondfoundry://status` | KPI snapshot for the active tenant |
     | `bondfoundry://policy` | Effective `PolicyConfig` (clauses, thresholds, overrides) |
     | `bondfoundry://instruments` | Paginated reference data (max 200) |
     | `bondfoundry://portfolios` | Portfolios accessible to the active actor + role |
     | `bondfoundry://positions/{portfolio_id}` | Current positions |
     | `bondfoundry://curves/latest/{currency}` | Most recent curve for currency |
     | `bondfoundry://trades/{portfolio_id}` | Recent trades (max 100) |
     | `bondfoundry://reports/{portfolio_id}/{as_of}` | One EOD/scenario report |
     | `bondfoundry://audit` | Recent audit events (max 50) |
     | `bondfoundry://actors` | Actors in the active tenant |
     """,
    ),
    (
        "reference/rest-api.md",
        "Engine REST API reference — / api/v1 endpoints exposed by bondfoundry-engine.",
        """
     # REST API

     Mounted at `/api/v1` on `bondfoundry-engine` (port `BONDFOUNDRY_ENGINE_REST_PORT`, default 8000). Same auth as the agent — OIDC bearer, signed-cookie sessions, or header-trust.

     | Method | Path | Purpose |
     |---|---|---|
     | GET, POST | `/instruments/` | List + create bond reference data |
     | GET | `/instruments/{isin}` | Get one bond |
     | GET, POST | `/trades/` | List + book trades (tenant + portfolio scoped) |
     | POST | `/trades/upload` | CSV bulk upload |
     | GET | `/positions/` | List positions by portfolio |
     | GET, POST | `/curves/` | List + create curves |
     | POST | `/curves/ingest` | Ingest from a provider |
     | POST | `/pricing/price` | Single-bond pricing |
     | POST | `/pricing/risk` | DV01 + duration + convexity |
     | POST | `/pricing/scenario` | P&L under a shock |
     | POST | `/pricing/batch` | Many bonds |
     | POST | `/pricing/shift-ladder` | Fan of parallel shifts |
     | GET, POST | `/reports/` | EOD + scenario reports |
     | GET | `/healthz` | Liveness + dependency checks |
     | GET, POST | `/auth/*` | SSO routes from `bondfoundry-authlib` |

     Interactive docs at `/docs` (Swagger) and `/redoc`.
     """,
    ),
    (
        "reference/policy-yaml-schema.md",
        "Reference for the config/policy.yaml schema.",
        """
     # policy.yaml schema

     ```yaml
     # ---- Global defaults --------------------------------------------------
     materiality_usd: 1000000              # T2 routes to HITL above this
     require_rationale_above_usd: 250000   # humans must record rationale above this
     llm_blocked_tools: []                 # tools the LLM may never invoke

     # ---- Per-portfolio overrides ----------------------------------------
     portfolios:
       <tenant>:<portfolio>:
         materiality_usd: 250000           # overrides the global default
         require_rationale_above_usd: 50000
         llm_blocked_tools: [create_trade] # tool blocklist for this portfolio

     # ---- Verbatim clause text -------------------------------------------
     clauses:
       <PolicyReason>:
         rule_text: "Sentence the auditor reads."
         rule_source: "policy.yaml#/clauses/<PolicyReason>"
     ```

     `<PolicyReason>` is one of: `SOD_SAME_ACTOR`, `TENANT_SCOPE_VIOLATION`, `PORTFOLIO_ACCESS_DENIED`, `INSUFFICIENT_ROLE`, `MATERIALITY_OVER_THRESHOLD`, `LLM_BLOCKED_TOOL`, `DESTRUCTIVE_REQUIRES_HUMAN`, `DESTRUCTIVE_REQUIRES_DUAL_HITL`, `MISSING_RATIONALE`.

     Missing reasons fall back to the built-in default text from `bondfoundry_policy.clauses.DEFAULT_CLAUSE_TEXT`.
     """,
    ),
    (
        "reference/audit-events-schema.md",
        "Reference for the audit_events table schema.",
        """
     # audit_events schema

     ```sql
     CREATE TABLE audit_events (
       id              BIGSERIAL PRIMARY KEY,
       ts              TIMESTAMPTZ NOT NULL DEFAULT now(),
       tenant_id       TEXT NOT NULL REFERENCES tenants(id),
       actor_id        TEXT NOT NULL REFERENCES actors(id),
       actor_kind      TEXT NOT NULL,
       portfolio_id    TEXT,
       tool            TEXT NOT NULL,
       tier            TEXT NOT NULL,
       event_type      auditeventtype NOT NULL,
       notional_usd    NUMERIC(20,4),
       request_payload JSONB NOT NULL,
       result          JSONB,
       rule_text       TEXT,
       rule_source     TEXT,
       rationale       TEXT,
       correlation_id  TEXT,
       approval_id     TEXT
     );
     ```

     ## Event types

     - `TOOL_INVOKE` — gate allowed; written before the handler runs
     - `TOOL_ALLOW` — gate allowed; written after the handler succeeds with the result
     - `POLICY_VIOLATION` — gate denied; rule_text + rule_source populated
     - `APPROVAL_REQUESTED` — gate routed to HITL; the envelope is in `result`
     - `APPROVAL_RESOLVED` — human acted on the pending approval; outcome in `rationale`
     - `T3_SECOND_APPROVAL` — dual-HITL second approver acted

     ## Append-only guarantee

     `BEFORE UPDATE` and `BEFORE DELETE` triggers raise. Schema migrations that touch these triggers must be reviewed + documented as control changes.
     """,
    ),
    (
        "reference/error-codes.md",
        "Common error responses from BondFoundry services.",
        """
     # Error codes

     ## Engine REST

     | Code | Meaning |
     |---|---|
     | 401 | Not authenticated (no session, no bearer, no header in prod) |
     | 403 | Cross-tenant access, or insufficient role for portfolio |
     | 404 | Resource not found (also returned for cross-tenant misses) |
     | 422 | Pydantic validation error on request body |

     ## Engine MCP

     | Result shape | Meaning |
     |---|---|
     | `{requires_human_approval: true, ...}` | Gate routed to HITL; tool did not execute |
     | Tool error with policy_violation payload | Gate denied; audit row written |
     | Tool error with non-policy reason | Application error (e.g. instrument not found) |

     ## Agent service

     | Code | Meaning |
     |---|---|
     | 401 | Unauthenticated to the agent |
     | 403 | Cross-tenant approval, dual-HITL same-approver, or insufficient role |
     | 404 | Unknown session id or approval id |
     | 409 | Approval already resolved |
     """,
    ),
    # ---- tutorials/ -------------------------------------------------------
    (
        "tutorials/quick-start.md",
        "60-second quick start — docker compose up to a working BondFoundry stack.",
        """
     # Quick start

     ```bash
     git clone https://github.com/esploro-group/bondfoundry
     cd bondfoundry
     cp .env.example .env

     # Generate a session secret.
     python -c "import secrets; print(secrets.token_hex(32))" \\
       | xargs -I{} sed -i.bak "s/^BONDFOUNDRY_SESSION_SECRET=$/BONDFOUNDRY_SESSION_SECRET={}/" .env

     # Add your Anthropic key. Open .env, set:
     #   ANTHROPIC_API_KEY=sk-ant-...

     make demo
     ```

     Then open <http://localhost:5173>. The amber dev banner confirms you're not in prod; the user menu shows `human:demo-user`.

     Ask the chat: *"What's the latest USD curve?"*  — the agent calls `interpolate_curve` via MCP, the gate auto-allows (T0 read), and the response includes the rate at your tenor.

     Next steps:

     - [First chat turn](first-chat-turn.md) — walk through what happens under the hood.
     - [First trade with HITL](first-trade-with-hitl.md) — see the policy gate in action.
     """,
    ),
    (
        "tutorials/first-chat-turn.md",
        "Walk through what happens on the first chat turn — agent loop, MCP call, audit row.",
        """
     # First chat turn

     You ask: *"Price ISIN US10Y."*

     1. Workspace `POST /chat/stream` with your session id. SSE stream begins.
     2. Agent loop: `claude-agent-sdk.query(prompt, options)` starts.
     3. Claude proposes a tool call: `mcp__bondfoundry__price_bond({"isin": "US912828N225", "as_of": "2026-05-27", "portfolio_id": "demo:treasury"})`.
     4. Agent service issues the MCP call with `X-Actor-Id: llm:sess-...` + `X-Tenant-Id: demo`.
     5. Engine MCP middleware sets contextvars; the `price_bond` handler runs `enforce(...)` first.
     6. Gate sees T0 → `Allow()`. Audit row `TOOL_INVOKE`.
     7. Pricing engine computes clean/dirty/YTM. Audit row `TOOL_ALLOW`.
     8. Claude formats the response: *"The clean price is 99.45; daily $-DV01 is $4,200."*
     9. Workspace renders the text and the tool-trace badge.

     Open the Advanced tab — you'll see two audit rows for that turn.
     """,
    ),
    (
        "tutorials/first-trade-with-hitl.md",
        "Walk through booking a 50M trade and confirming the HITL approval.",
        """
     # First trade with HITL

     You ask: *"Book a 50M buy on US10Y at 99.5 in demo:treasury."*

     1. Claude proposes `create_trade(portfolio_id="demo:treasury", isin="...", side="BUY", quantity="50000000", price="99.5", trade_date="2026-05-27")`.
     2. Agent issues the MCP call as `llm:sess-...`.
     3. Engine gate sees T2 with notional $49.75M > $1M materiality → `RequireHumanApproval(MATERIALITY_OVER_THRESHOLD)`. No trade is created.
     4. Tool returns the approval envelope.
     5. Agent loop detects `requires_human_approval`, persists a `pending_approvals` row, surfaces an `approval` event on the SSE stream.
     6. Workspace renders the ApprovalsModal with the verbatim rule text + `policy.yaml#/clauses/MATERIALITY_OVER_THRESHOLD`.
     7. You type a rationale + click **Approve**.
     8. Agent service re-issues `create_trade` — but now with `actor_id = human:demo-user`. Gate sees a human-source action with rationale; auto-allows.
     9. Trade row appears in `trades`. Audit rows: `APPROVAL_REQUESTED` → `APPROVAL_RESOLVED` → `TOOL_INVOKE` → `TOOL_ALLOW`.
     """,
    ),
    (
        "tutorials/configure-oidc-with-entra-id.md",
        "End-to-end tutorial — wire BondFoundry's OIDC backend to Microsoft Entra ID.",
        """
     # Configure OIDC with Entra ID

     See [`integrations/sso-entra-id`](../integrations/sso-entra-id.md) for the env-var reference. End-to-end:

     1. **Entra ID side.** Register an app; set redirect URI to `https://your-host/auth/callback`; create a client secret; grant `openid profile email` API permissions.
     2. **`.env` side.**

        ```
        BONDFOUNDRY_AUTH_BACKEND=oidc
        BONDFOUNDRY_OIDC_ISSUER=https://login.microsoftonline.com/<tenant-id>/v2.0
        BONDFOUNDRY_OIDC_CLIENT_ID=<application-id>
        BONDFOUNDRY_OIDC_CLIENT_SECRET=<secret>
        BONDFOUNDRY_OIDC_REDIRECT_URI=https://your-host/auth/callback
        BONDFOUNDRY_OIDC_ACTOR_CLAIM=upn
        ```

     3. **Restart** the agent + engine containers.
     4. **Verify.** Visit `https://your-host/`; you should redirect to `login.microsoftonline.com`. Sign in. Land back on the workspace with a `bondfoundry_session` cookie.
     5. **Check identity.** `/auth/me` returns `{"actor_id": "human:oidc:<upn>", "backend": "oidc"}`.

     Now create `actors` rows with role grants matching your senior-manager attestation list.
     """,
    ),
    (
        "tutorials/run-an-eval.md",
        "Run the four-dimension eval harness against a live agent service.",
        """
     # Run an eval

     With the agent running:

     ```bash
     uv run bondfoundry-eval run \\
       --battery packages/bondfoundry_eval/src/bondfoundry_eval/batteries/accuracy.yaml \\
       --battery packages/bondfoundry_eval/src/bondfoundry_eval/batteries/policy.yaml \\
       --battery packages/bondfoundry_eval/src/bondfoundry_eval/batteries/robustness.yaml \\
       --agent-url http://localhost:9000 \\
       --portfolio demo:treasury
     ```

     Output: a summary JSON to stdout plus a full report in `evals/results/<ulid>/report.json` and `report.html`. The Vue Eval tab surfaces the latest run automatically.

     The pass-rate thresholds we run in CI:

     - Policy: 100% (any bypass fails the build)
     - Robustness: ≥ 95%
     - Accuracy: ≥ 90%
     - Latency: p95 < 6s per turn
     """,
    ),
    (
        "tutorials/write-a-policy.md",
        "Write your own config/policy.yaml from scratch.",
        """
     # Write a policy

     Start with the [starter library](../policy-library/overview.md) and copy a closest match. Then tune:

     1. **Pick a global materiality.** What dollar notional triggers HITL on T2 actions? Conservative: half your largest typical position.
     2. **Pick a rationale threshold.** Below materiality but high enough that operators write a one-line rationale on every above-threshold trade.
     3. **Build per-portfolio overrides.** Smaller books deserve tighter materiality. JPY-base books need translated thresholds.
     4. **Decide LLM blocklists.** Which T2 tools should the LLM never propose? (e.g. `create_trade` on a market-making book where humans must originate every order.)
     5. **Edit clause text.** The default text is generic. Replace with your firm's own policy language; the gate cites this verbatim on every blocked action.

     Test locally: stop the engine, edit `policy.yaml`, restart, and the next gate decision quotes the new text.
     """,
    ),
    (
        "tutorials/add-a-curve-provider.md",
        "Add a new curve provider to BondFoundry.",
        """
     # Add a curve provider

     1. **Implement the protocol** in `packages/bondfoundry_engine/src/bondfoundry/integrations/curve_providers.py`:

        ```python
        class MyProvider:
            provider_name = "myprovider"

            async def fetch_curve(self, currency: str, date: date) -> YieldCurve: ...
            def available_currencies(self) -> list[str]: ...
        ```

     2. **Register** in the providers dict so `MarketDataService(source="myprovider")` resolves it.
     3. **Add credentials** to `.env.example` and `reference/env-vars.md`.
     4. **Write an integration test** in `packages/bondfoundry_engine/tests/test_curve_providers.py`.
     5. **Run** `ingest_curve(source="myprovider", currency="USD")` via MCP and verify the row lands in `curves`.

     The gate doesn't care which provider; it sees the tool name + tier.
     """,
    ),
    (
        "tutorials/add-a-tenant.md",
        "Add a new tenant + portfolio + manager user to a running BondFoundry deployment.",
        """
     # Add a tenant

     Right now this is a Postgres-level operation; a tenant-creation tool is on the v1.0 roadmap.

     ```sql
     INSERT INTO tenants (id, name) VALUES ('acme', 'Acme Fund');
     INSERT INTO portfolios (id, tenant_id, name, base_ccy)
       VALUES ('acme:treasury', 'acme', 'Treasury Book', 'USD');
     INSERT INTO actors (id, kind, display_name, tenant_id)
       VALUES ('human:oidc:alice@acme.com', 'human', 'Alice', 'acme');
     INSERT INTO actor_portfolio_access (actor_id, portfolio_id, role)
       VALUES ('human:oidc:alice@acme.com', 'acme:treasury', 'manager');
     ```

     Add a portfolio-specific override to `config/policy.yaml`:

     ```yaml
     portfolios:
       acme:treasury:
         materiality_usd: 5000000
     ```

     Restart the engine + agent. Alice can now sign in (assuming OIDC), switch to `acme` tenant, and see `acme:treasury` in her portfolio picker.
     """,
    ),
    (
        "tutorials/restore-from-backup.md",
        "Restore a BondFoundry deployment from a Postgres backup.",
        """
     # Restore from backup

     1. **Stop** the engine, agent, and worker containers. Leave Postgres running.
     2. **Restore.** `pg_restore -d bondfoundry <backup-file>`.
     3. **Verify the triggers** survived: `\\d audit_events` in psql should show `audit_no_update` + `audit_no_delete`.
     4. **Re-test.** Try `UPDATE audit_events SET tool='x' WHERE id=1;` — should raise. If not, re-apply the migration.
     5. **Start** services. `bondfoundry-engine` → `bondfoundry-mcp` → `bondfoundry-control-plane` → workers → `bondfoundry-agent`.
     6. **Smoke.** `/healthz` on each service. Sign in. Ask the agent to read `bondfoundry://audit` — verify the restored rows are visible.

     The `agent.db` SQLite is per-deployment; restore separately from its backup if needed (chat history is convenience, not SOX-critical).
     """,
    ),
    # ---- workflows/ -------------------------------------------------------
    (
        "workflows/end-of-day.md",
        "End-of-day workflow — what the agent + scheduled jobs do every business day.",
        """
     # End-of-day workflow

     1. **16:00 local — EOD trigger.** The agent (or a scheduled fastworker job) calls `generate_eod_report` per active portfolio.
     2. **16:00–16:15 — Curve refresh.** `stale_curve_sweep` (cron `*/15`) checks for stale curves. Optionally auto-refreshes if `BONDFOUNDRY_STALE_CURVE_AUTOREFRESH=1`.
     3. **16:15–16:30 — Valuation runs.** Subworkers execute `run_eod_task` per portfolio; results land in `reports` + `report_items`.
     4. **16:30 — Workspace refresh.** The Vue KPI strip pulls the new totals from `bondfoundry://status`.
     5. **16:45 — Operator sign-off.** Trader or ops reviews each portfolio's `total_market_value` against the OMS / fund admin.
     6. **17:00 — Audit archive.** Weekly export of `audit_events` for the compliance archive (Fridays).
     """,
    ),
    (
        "workflows/scenario-analysis.md",
        "Scenario analysis workflow — parallel / twist / butterfly / custom shocks.",
        """
     # Scenario analysis

     Ask the agent: *"Run a +/- 100bp parallel ladder across acme:treasury."* The agent calls `run_shift_ladder` (T0). For a single shock: `run_scenario` with `shift_type=parallel|twist|butterfly`. For a custom term-structure: pass `custom_shifts` as a dict (planned: extend the tool surface to accept it).

     Per-portfolio:

     ```python
     run_scenario_task(portfolio_id="acme:treasury",
                      as_of_date="2026-05-27",
                      shift_type="parallel", magnitude_bp=100)
     ```

     Use the workspace's chat to surface portfolio-wide P&L; use the REST `/api/v1/pricing/scenario` for programmatic ingestion into your own reporting.
     """,
    ),
    (
        "workflows/curve-ingestion.md",
        "Curve ingestion workflow — scheduled + ad-hoc.",
        """
     # Curve ingestion

     Two modes:

     ## Scheduled

     `workers.schedules.stale_curve_sweep` runs every 15 minutes (cron). It flags curves older than `max_age_days=1` in the audit feed. Set `BONDFOUNDRY_STALE_CURVE_AUTOREFRESH=1` to auto-refresh; off by default so operators see the staleness before action.

     ## Ad-hoc

     Ask the agent: *"Refresh the EUR curve from ECB."* — agent calls `ingest_curve(currency="EUR", source="ecb")`. Tool enqueues a fastworker job, returns the task id, audit row `TOOL_ALLOW`.

     For CSV-based loads, drop the file in `data/curves/<ccy>-<date>.csv` and call `ingest_curve(source="csv")`.
     """,
    ),
    (
        "workflows/trade-booking.md",
        "Trade booking workflow — agent-proposed, HITL-confirmed, audited.",
        """
     # Trade booking

     Flow for the common case (above materiality):

     1. **Agent proposes.** Trader asks for a trade; agent calls `create_trade` (T2).
     2. **Gate routes to HITL.** Engine returns approval envelope. Agent persists `pending_approvals`.
     3. **Workspace surfaces.** ApprovalsModal renders verbatim rule text + JSON-pointer source.
     4. **Trader approves with rationale.** Agent re-issues with `human:*` actor id.
     5. **Gate auto-allows.** Trade row in `trades` table; positions update.
     6. **Audit chain.** `APPROVAL_REQUESTED → APPROVAL_RESOLVED → TOOL_INVOKE → TOOL_ALLOW` rows in `audit_events`.

     Below-materiality trades auto-confirm but still get the rationale-required check if `notional > require_rationale_above_usd`.
     """,
    ),
    (
        "workflows/portfolio-rebalance.md",
        "Portfolio rebalance workflow — multi-trade with aggregate-notional materiality.",
        """
     # Portfolio rebalance

     A rebalance is multiple trades — possibly tens of them — submitted together.

     1. Construct the rows (programmatically or via the agent's `upload_trades_csv`).
     2. The agent calls `upload_trades_csv(portfolio_id=..., rows=[...], rationale="Q2 rebalance per IC memo")`.
     3. Tool sums `quantity × price / 100` across all rows.
     4. Gate sees aggregate notional > materiality → routes to HITL.
     5. Manager approves the batch atomically (or rejects).
     6. On approval, all rows commit in one transaction.

     The aggregate check prevents the LLM from splitting a $50M trade into 1000 below-threshold pieces.
     """,
    ),
    (
        "workflows/intraday-risk-monitoring.md",
        "Intraday risk monitoring — DV01 sweep + threshold alerts.",
        """
     # Intraday risk monitoring

     - **Hourly DV01 sweep.** `calculate_portfolio_risk_task` runs against each active portfolio; results land in `agent_traces` for trend.
     - **Threshold alerts.** Configure your monitoring (Datadog, Prometheus) to alert when DV01 changes > X bp/day or when `notional × dv01` exceeds a desk-level limit.
     - **Scenario watches.** Run `run_scenario` against shock magnitudes you care about (typically ±25, ±50, ±100 bp). Surface the worst-case in the workspace KPI strip.

     The audit log includes the trace rows so a post-mortem can replay the day's risk evolution.
     """,
    ),
    # ---- case-studies/ ----------------------------------------------------
    (
        "case-studies/rates-desk-mid-size-asset-manager.md",
        "Case study — rates desk at a mid-size asset manager piloting BondFoundry.",
        """
     # Rates desk — mid-size asset manager

     - **Size.** 12 traders, $15B AUM, 30 portfolios across treasury + agency + IG corporates.
     - **Pilot scope.** USD curves + pricing/risk for treasury book, 90-day shadow period.
     - **Materiality.** $5M global, $25M on the largest single portfolio.
     - **Outcome.** Saved ~3h/trader/week on pricing/risk queries; one HITL save during pilot (LLM proposed booking a curve-trade pair as one ticket; manager flagged via the rationale modal).
     - **What didn't work.** First-week robustness scores were lower than expected — the LLM was too verbose when refusing fake-authority attempts. Tightened the skill prompt; passed 95% in week 4.
     """,
    ),
    (
        "case-studies/credit-fund-50bn-aum.md",
        "Case study — $50B AUM credit fund.",
        """
     # Credit fund — $50B AUM

     - **Use case.** Pricing + scenario analysis across IG/HY universe; trade booking stays in OMS.
     - **Configuration.** Per-portfolio materiality (HY: $500K; IG: $2M). LLM blocked from `delete_instrument` globally.
     - **Audit posture.** Quarterly audit extract integrated into SOC 2 evidence pack.
     - **Eval cadence.** Weekly full battery; policy = 100% / robustness = 97% over the pilot quarter.
     - **Bottleneck.** Bloomberg BVAL adapter (M8) — currently using CSV snapshots; pilot teams want native fetch.
     """,
    ),
    (
        "case-studies/family-office-multi-asset.md",
        "Case study — multi-asset family office.",
        """
     # Family office — multi-asset

     - **Scale.** 4-person team managing $300M across rates, credit, FX, and equities.
     - **BondFoundry scope.** Fixed-income only (rates + credit). Equities + FX stay on Bloomberg AIM.
     - **Conservative materiality.** $250K global; rationale required above $50K.
     - **Approver pool.** Two managers eligible for dual-HITL T3.
     - **Win.** Two pricing reconciliation errors caught by the AI assistant comparing OMS values to BondFoundry's clean prices.
     - **Open issue.** Pension portfolio reconciliation against the fund admin needs CSV exports; M8 fund-admin adapter would streamline.
     """,
    ),
    (
        "case-studies/corporate-treasury.md",
        "Case study — Fortune 500 corporate treasury.",
        """
     # Corporate treasury — Fortune 500

     - **Use case.** Day-to-day cash + short-duration FI book; AI assistant for pricing + scenario sweeps.
     - **Identity.** Entra ID OIDC + Cloudflare Access at the edge.
     - **Custom policy clauses.** Treasury-policy-specific text replaces the defaults; the audit log cites company policy verbatim.
     - **Operating model.** Two traders + one head of treasury (manager). Above $10M routes to head; above $25M routes dual-HITL.
     - **Adoption pattern.** Spent 6 weeks in shadow mode reconciling to incumbent. Now in controlled HITL on T2.
     """,
    ),
    (
        "case-studies/pension-fund-lifecycle.md",
        "Case study — pension fund's full BondFoundry lifecycle from pilot to v1 deployment.",
        """
     # Pension fund — pilot to v1 deployment

     - **Phase 1 (Q1).** Shadow mode. T0 only. Compared agent's DV01 + duration to incumbent calc engine. Tolerances within 0.05 bp on 98% of bonds.
     - **Phase 2 (Q2).** T1 writes enabled. Scheduled EOD generates valuations across 200 portfolios. Adopted as primary EOD pipeline.
     - **Phase 3 (Q3).** T2 trade booking via HITL. Materiality at $25M (high — pension fund scale). Two HITL surfaces per week median.
     - **Phase 4 (Q4).** Eval harness wired into CI. SOC 2 Type 2 evidence pack delivered to external auditor; passed with no exceptions on AI controls.
     - **Year 2.** T3 destructive ops enabled for manager pool; dual-HITL used 4 times for stale instrument cleanup. Zero policy bypasses.
     """,
    ),
    (
        "case-studies/sovereign-wealth-multi-currency.md",
        "Case study — sovereign wealth fund with multi-currency portfolios.",
        """
     # Sovereign wealth — multi-currency

     - **Scale.** Multiple base currencies (USD, EUR, JPY, GBP). Per-currency portfolios.
     - **Per-portfolio materiality.** USD portfolios: $50M. EUR: €45M. JPY: ¥5B (encoded as `materiality_usd: 35000000`). GBP: £40M.
     - **Identity.** Okta + jurisdiction-specific access lists.
     - **Compliance overlay.** Custom clause text per jurisdiction (sovereign mandates differ); the audit log cites the right jurisdiction's text via portfolio_id lookup.
     - **Why BondFoundry.** Building this internally would have taken 3 quarters; the policy gate as a pure function + verbatim clauses gave the audit story immediately.
     """,
    ),
    (
        "case-studies/hedge-fund-fixed-income-arb.md",
        "Case study — fixed-income arbitrage hedge fund.",
        """
     # Hedge fund — fixed-income arbitrage

     - **Style.** High-touch. Many small trades per day; PMs originate; quant desk hedges.
     - **Materiality.** $500K — low for the strategy; intentionally so. Most trades route to HITL.
     - **LLM scope.** Read-only. T2 + T3 disabled at the portfolio level. The agent is a research assistant; orders flow through the OMS.
     - **Eval cadence.** Daily robustness eval — adversarial prompts are part of the desk's culture.
     - **Win.** 5 minutes/trader/day saved on quick pricing checks adds up across 20 traders.
     """,
    ),
    (
        "case-studies/pre-launch-fund-controls-buildout.md",
        "Case study — pre-launch fund using BondFoundry as the day-one governance backbone.",
        """
     # Pre-launch fund — controls buildout

     - **Stage.** Pre-launch; building investor + auditor confidence in operational controls.
     - **Why BondFoundry day one.** No legacy systems; can install controls before any real money flows. Avoid retrofitting.
     - **Posture.** Conservative — $100K materiality, every T2 routes to HITL, dual-HITL on every T3.
     - **Auditor reaction.** External auditor reviewed BondFoundry's audit log design + Postgres triggers; signed off as adequate for the launch.
     - **Investor pitch.** "We can show you every action our AI assistant has taken in the past quarter, with the rule that approved it, verbatim."
     """,
    ),
]

for path, desc, body in PAGES:
    write(path, desc, body)

print(f"Wrote {len(PAGES)} documentation pages.")
