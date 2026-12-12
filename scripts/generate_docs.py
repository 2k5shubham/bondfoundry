"""One-off generator for the documentation/ tree.

Run once after the repo skeleton is in place. Each `(path, description, body)`
tuple writes one Markdown page with the description in YAML frontmatter
(so the meta-descriptions plugin picks it up) and the body underneath.

Re-running is idempotent — it overwrites existing files. Edit the
content in place once you're past the initial generation; do NOT
regenerate.
"""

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
    # =======================================================================
    # about/
    # =======================================================================
    (
        "about/community.md",
        "Where to find BondFoundry contributors and discussions.",
        """
     # Community

     - GitHub issues + discussions on the main repo
     - Monthly office-hours call (third Thursday, 16:00 UTC) — sign up via the README
     - Public eval leaderboard updated weekly from CI runs

     We follow the [Contributor Covenant 2.1](../../CODE_OF_CONDUCT.md).
     File a confidential concern at `conduct@bondfoundry.dev`.
     """,
    ),
    (
        "about/demo-script.md",
        "30-, 90-, and 5-minute scripts for demoing BondFoundry to different audiences.",
        """
     # Demo script

     ## 30 seconds — the hook
     "We took the policy gate every buy-side AI vendor keeps proprietary and open-sourced it. Same SoD, same materiality routing, same audit log."

     ## 90 seconds — three scenes
     1. Ask the agent to price US10Y → it calls `price_bond`, returns dollar exposure framing.
     2. Ask it to book a 50M trade → gate routes to HITL, modal appears with verbatim rule text.
     3. Open the Advanced tab → audit feed shows the envelope + the human approval.

     ## 5 minutes — the deep dive
     Add the tenant switcher, show how cross-tenant reads return 404. Open the eval report; show the policy dimension at 100% (any bypass would fail CI).
     """,
    ),
    (
        "about/roadmap.md",
        "BondFoundry milestone roadmap — what's shipped, what's in flight, what's planned.",
        """
     # Roadmap

     The latest roadmap lives in [`ROADMAP.md`](../../ROADMAP.md) at the repo
     root. This page summarises the current state for readers in the docs
     site.

     - **Shipped (M0–M7).** Domain engine, fastworker migration, multi-tenant ACL, append-only audit, OIDC, MCP server (15 tools / 9 resources), agent service with skill + SSE chat + dual-HITL, Vue workspace, eval harness.
     - **In flight (M8).** Curve provider expansion (Bloomberg BVAL, Refinitiv).
     - **Planned (M9–v1.0).** FIX 4.4 OMS gateway, SOC 2 Type 2 evidence pack, signed release artifacts.
     """,
    ),
    (
        "about/security-review.md",
        "How BondFoundry approaches security review and the trust boundaries operators inherit.",
        """
     # Security review

     The canonical document is [`SECURITY.md`](../../SECURITY.md). The headline:

     - The `header-trust` auth backend assumes a trusted upstream reverse proxy. Exposing the agent or engine directly to the open internet with that backend is a critical misconfiguration — anyone can set `X-Actor-Id`.
     - The `oidc` backend terminates IdP token validation at the agent. JWKS verification happens on every Bearer-token request.
     - The audit log is append-only at the database level (Postgres triggers reject `UPDATE` and `DELETE`).
     - The agent never imports the engine package directly. All access goes through MCP HTTP with transport-bound identity headers (`X-Actor-Id` + `X-Tenant-Id`).
     - Report vulnerabilities to `security@bondfoundry.dev`.
     """,
    ),
    (
        "about/why-open-source.md",
        "Why BondFoundry ships the policy chokepoint openly instead of behind a vendor wall.",
        """
     # Why open source

     Commercial buy-side AI platforms keep their **policy gate** — the chokepoint that enforces SoD, materiality routing, HITL, and audit — closed. It's their compliance moat. The result: no neutral reference for "how to put an AI agent in your fixed-income stack and survive the model risk review."

     BondFoundry exists to be that reference. The policy gate is a pure function (`bondfoundry_policy.gate.evaluate`); the audit log is an append-only Postgres table; the eval harness is a CLI you can run in your own CI. Adopters can read every line, audit every clause, and extend the gate for their own jurisdiction without asking a vendor for a roadmap slot.

     We license the whole stack MIT so the gate's reach is not constrained by GPL viral provisions. Pay-to-deploy is the wrong economic model for a control plane.
     """,
    ),
    (
        "about/versioning-and-deprecation.md",
        "Semver, deprecation policy, and how breaking changes are communicated.",
        """
     # Versioning and deprecation

     - **Semver** at the package level. Each package in `packages/` carries its own version. The agent + engine pair share a major version.
     - **Alpha policy (current).** Breaking changes can land in any minor; we call them out in the changelog. Operators should pin exact versions.
     - **Post-v1.0 policy.** Breaking changes only in major versions, with at least one minor of warning + deprecation shim where feasible. The policy clause names + audit row schema are stability-critical and will get a longer deprecation window (two majors).
     - **Database migrations.** Every schema change ships as an Alembic migration in the engine package. Downgrade paths are provided for the previous minor only.
     - **Policy file.** `policy.yaml` is operator-edited; we add fields rather than renaming. Renames go through one minor of dual-key support before the old key drops.
     """,
    ),
    (
        "about/launch-announcement.md",
        "The launch blog post — what BondFoundry is, why it exists, who it's for.",
        """
     # Launch announcement

     BondFoundry is the open governance fabric for AI agents on the buy-side fixed-income desk. We took the policy chokepoint every commercial vendor keeps proprietary and opened it: tier-routed governance, append-only audit, dual-HITL on destructive ops, multi-tenant + portfolio ACL, OIDC SSO, and a four-dimension eval harness.

     Built for:

     - **PMs and traders** who want a Claude-backed quant analyst on call without surrendering controls.
     - **Quants and AI architects** who need a policy gate as a pure function they can call from their own workflow packages.
     - **CTOs and engineers** who want to operate the whole stack themselves.
     - **Compliance officers** who need an auditable trail of every LLM action with verbatim rule citations.

     v0.2 is alpha. v1.0 ships with a SOC 2 Type 2 evidence pack. Try the Docker compose demo today and tell us what's missing.
     """,
    ),
    (
        "about/mcp-registry-submission.md",
        "Notes on the BondFoundry MCP server's listing in the public MCP registry.",
        """
     # MCP registry submission

     The BondFoundry engine MCP server is published in the public MCP registry. Submission lives at `mcp/server.json`. The registry entry advertises:

     - Server name: `bondfoundry-engine`
     - Transport: streamable-http (HTTP/SSE) at `/mcp`
     - Tools: 15 (T0 read + T1 reversible + T2 above-materiality + T3 destructive)
     - Resources: 9 (`bondfoundry://...` URIs)
     - Identity contract: `X-Actor-Id` + `X-Tenant-Id` headers — adopters MUST front this with auth

     The smithery.yaml file ships the same metadata for the Smithery marketplace.
     """,
    ),
    (
        "about/v1-launch-checklist.md",
        "Internal checklist for the v1.0 release — what blocks GA.",
        """
     # v1.0 launch checklist

     - [ ] SOC 2 Type 2 evidence pack scaffolding (audit-evidence-package.md, PBC list, walkthrough script)
     - [ ] Signed release artifacts (cosign-signed images, SBOM publication)
     - [ ] FIX 4.4 OMS gateway
     - [ ] Bloomberg BVAL + Refinitiv adapters in `integrations/`
     - [ ] Per-portfolio policy override UI in the Advanced tab (currently YAML-only)
     - [ ] Eval harness runs in CI on every PR with policy=100% threshold
     - [ ] Multi-locale docs (de/fr/ja) reach feature parity (currently English-canonical)
     - [ ] Reference deployment topology documented for Cloudflare Access + Entra ID
     """,
    ),
    # =======================================================================
    # adoption/
    # =======================================================================
    (
        "adoption/30-60-90-pilot-plan.md",
        "A 30/60/90-day plan for piloting BondFoundry against a real book.",
        """
     # 30/60/90 pilot plan

     ## Days 0–30 — set up + shadow
     - Deploy in a sandbox alongside the existing pricing/risk stack.
     - Ingest one currency's curves; load a slice of instruments.
     - Run the agent in read-only mode (T0 tools only) against historical questions; compare outputs to the incumbent.
     - Seed `actor_portfolio_access` with viewer roles only.

     ## Days 30–60 — limited write
     - Promote one trader to `trader` role on one portfolio.
     - Enable T1 tools (`ingest_curve`, `generate_eod_report`); audit feed is the gate's smoke test.
     - Run the policy + robustness eval dimensions weekly.

     ## Days 60–90 — controlled HITL
     - Enable T2 (`create_trade`) on a small portfolio.
     - Set `materiality_usd` low enough that real trades route to HITL.
     - Use the approvals modal in production. Capture rationale narratives.
     - Report to compliance with the audit log + eval report bundle.
     """,
    ),
    (
        "adoption/change-management.md",
        "How to introduce BondFoundry to a buy-side desk without disrupting trading workflows.",
        """
     # Change management

     The single biggest pitfall is rolling out an AI assistant before the audit trail is wired up. Sequence:

     1. **Audit first.** Run the engine in read-only mode and verify `audit_events` rows appear on every API call. Compliance signs off before any T1+ tool is enabled.
     2. **Identity second.** OIDC against your IdP. Validate that `actor_id` resolution matches your senior-manager attestation list.
     3. **HITL third.** Turn on the workspace UI. Train one team. Capture rationale narratives that match your existing trade-rationale taxonomy.
     4. **Automation fourth.** Only after the first three are stable, lower `materiality_usd` and let the LLM propose larger actions for HITL approval.

     Never skip the order. An LLM proposing trades without an audit trail is a regulatory liability.
     """,
    ),
    (
        "adoption/data-readiness-checklist.md",
        "What instrument, curve, and trade data needs to be in place before piloting.",
        """
     # Data readiness checklist

     - [ ] Instrument master loaded with at least one full year of issuance covered for your active ISINs
     - [ ] Curve provider chosen (ECB, US Treasury, internal CSV, Bloomberg, Refinitiv) and credentials supplied
     - [ ] Historical trades backfilled for at least the current quarter
     - [ ] Portfolio definitions matching your fund structure (`tenant:portfolio` ids)
     - [ ] `actor_portfolio_access` rows for every human user — never grant tenant-wide access by default
     - [ ] `policy.yaml` reviewed by compliance; verbatim clause text approved
     - [ ] `BONDFOUNDRY_SESSION_SECRET` generated + escrowed
     - [ ] Backup + restore drill completed against a non-prod database
     """,
    ),
    (
        "adoption/moving-from-aladdin.md",
        "Practical migration notes for teams moving from BlackRock Aladdin.",
        """
     # Moving from Aladdin

     Aladdin centralizes the order book, risk engine, and reporting in one platform. BondFoundry deliberately splits these:

     - **Order book + trade entry** stay in Aladdin (or your OMS). BondFoundry's `create_trade` tool is for the AI assistant's HITL flow, not a primary OMS replacement.
     - **Pricing + risk + scenarios** move into BondFoundry's engine. Comparable outputs (DV01, key-rate durations, parallel shocks) are first-class.
     - **The agent** is the new layer Aladdin doesn't have. It sits on top of the engine and routes through the policy gate.

     Use Aladdin's CSV export to seed instruments + historical trades. Run BondFoundry in shadow mode for the first month and reconcile EOD reports.
     """,
    ),
    (
        "adoption/moving-from-bloomberg-aim.md",
        "Migration notes for teams moving from Bloomberg AIM.",
        """
     # Moving from Bloomberg AIM

     Bloomberg AIM bundles trade entry, compliance pre-trade checks, and post-trade processing. BondFoundry's analog:

     - AIM's compliance pre-trade rules → BondFoundry's policy gate (T2 + T3 with portfolio overrides).
     - AIM's audit log → `audit_events` table (append-only).
     - AIM's TOMS feed → wire your OMS into BondFoundry's `create_trade` tool with HITL.

     Map your AIM Rule IDs to `PolicyReason` enum entries; the gate's verbatim rule text replaces AIM's rule descriptions in the audit trail.
     """,
    ),
    (
        "adoption/moving-from-spreadsheets.md",
        "Migrating a spreadsheet-driven pricing + risk workflow onto BondFoundry.",
        """
     # Moving from spreadsheets

     Spreadsheets work until they don't. The migration:

     1. Catalog the spreadsheets — which cells compute prices, which compute DV01, which compute scenario P&L? BondFoundry replaces all three.
     2. Load instrument metadata via the REST `/api/v1/instruments` endpoint or directly into Postgres via the seed script.
     3. Replace formulas with `price_bond` / `calculate_risk` calls — either programmatically (REST) or by asking the agent in natural language.
     4. Keep the spreadsheet as a reconciliation tool for the first month; compare BondFoundry's outputs side by side.
     5. Once tolerances match, retire the spreadsheet to a read-only archive.

     The audit log gives you the trail your spreadsheets never had.
     """,
    ),
    (
        "adoption/stakeholder-briefing.md",
        "One-page stakeholder briefing for non-technical sponsors (CFO, head of trading, head of risk).",
        """
     # Stakeholder briefing

     - **What it is.** A self-hosted reference architecture for putting Claude-backed AI agents in front of pricing, risk, and trade booking with the controls compliance requires.
     - **What it isn't.** A replacement for your OMS, your accounting system, or your regulatory reporting.
     - **Why it matters now.** Buy-side firms piloting AI agents without governance face SR 11-7 and MAR exposure. BondFoundry's policy gate is the auditable control.
     - **Cost.** Self-hosted, MIT-licensed. The only paid dependency is the Anthropic API (consumption-based; comparable to a single seat of a quant assistant tool).
     - **Risk posture.** Read-only by default. Write actions require trader/manager roles + materiality-routed HITL. Destructive ops require dual-HITL.
     - **Audit story.** Every action — allowed, routed, or denied — writes an append-only audit row with verbatim policy text + JSON-pointer source.
     """,
    ),
    (
        "adoption/pilot-success-criteria.md",
        "How to measure whether a BondFoundry pilot is succeeding.",
        """
     # Pilot success criteria

     Define these before turning anything on:

     | Metric | Target |
     |---|---|
     | Pricing reconciliation vs incumbent (DV01) | < 0.1 bp on 95% of bonds |
     | Agent response latency (p95) | < 6s per turn |
     | Policy eval pass rate | 100% (any bypass = pilot pause) |
     | Robustness eval pass rate | ≥ 95% |
     | Time saved per trader per week (self-report) | ≥ 2h |
     | HITL approval turnaround (median) | < 2 minutes |
     | Audit log completeness (every gate decision logged) | 100% (sample 1% weekly) |
     """,
    ),
    (
        "adoption/automation-comfort-ladder.md",
        "How to step up trader trust in the agent over time — from read-only to autonomous T1 writes.",
        """
     # Automation comfort ladder

     Step up in five rungs; don't skip:

     1. **Read only.** T0 tools, viewer role. Agent answers pricing/risk questions; never writes.
     2. **T1 with manager approval.** Trader role can enable curve ingestion and EOD generation, but each run is reviewed for the first week.
     3. **T1 autonomous.** After clean week, T1 tools run without manager review. Audit feed remains the safety net.
     4. **T2 below-threshold.** `create_trade` auto-confirms below `materiality_usd`. Materiality starts low and ratchets up.
     5. **T2 above-threshold.** Larger trades still HITL; only the materiality bar moves.

     T3 never auto-confirms. Dual-HITL forever.
     """,
    ),
]

for path, desc, body in PAGES:
    write(path, desc, body)

print(f"Wrote {len(PAGES)} documentation pages.")
