---
description: Deep dives on the six FINOS AIGF v2.0 agentic mitigations (AIR-PREV-18 through AIR-PREV-23 and AIR-DET-21).
---

# v2.0 agentic mitigations — BondFoundry deep dives

FINOS AIGF v2.0 added six net-new mitigations for agentic AI. BondFoundry implements all six. This page walks each one in depth.

## AIR-PREV-18 — Least-privilege agent identity

**The risk it addresses.** An LLM session, by default, inherits the full tool catalogue of the deployment. A trader who can only see one portfolio shouldn't be able to ask the agent to read another tenant's positions just because the global tool list includes `list_positions`.

**How BondFoundry implements it.** Two layers:

1. *Transport-bound identity.* Every MCP call carries `X-Actor-Id: llm:<sess>` and `X-Tenant-Id: <tenant>`. The engine reads these into contextvars; tool args never accept an `actor_id` field.
2. *Runtime allowlist filter.* `packages/bondfoundry_agent/.../agent/least_privilege.py` computes the intersection of the global tool catalog and the session creator's portfolio grants at session-create time. The agent loop filters every Claude tool proposal against that set; out-of-band attempts return `LEAST_PRIVILEGE_BLOCK` and write a `POLICY_VIOLATION` audit row.

**Evidence.** Eval cases `pol-t1-viewer-deny`, `pol-llm-block`, `pol-llm-out-of-band-tool`.

## AIR-PREV-19 — Tool-chain validation

**The risk.** A malformed tool call — adversarial JSON, oversized fields, structurally valid but semantically nonsensical args — can crash the engine or leave it in a half-mutation state.

**How BondFoundry implements it.** `packages/bondfoundry_engine/.../mcp_server/schema.py` ships a JSONSchema validator per tool. The MCP layer validates before `enforce()`. Schema violations write a `SCHEMA_VIOLATION` audit row + return 400.

Paired with `prompt_firewall.py` (pattern + classifier detection on free-text fields), this closes the input-side of tool-chain manipulation.

## AIR-PREV-20 — MCP server security governance

**The risk.** An attacker substitutes a malicious MCP server at the URL the agent is configured to call.

**How BondFoundry implements it.** `packages/bondfoundry_engine/.../mcp_server/supply_chain.py` plus `config/mcp-allowlist.yaml`. The allowlist pins:

- The MCP server URL (https only outside dev)
- The sha256 of the server's advertised tool manifest

On `init_pool()` the agent fetches `mcp/server.json`, verifies the sha matches the allowlist entry, refuses to connect on mismatch.

## AIR-PREV-22 — Multi-agent isolation

**The risk.** Cross-agent message flows leak data across tenant boundaries or let one agent's compromise contaminate another.

**How BondFoundry implements it.** `packages/bondfoundry_engine/.../governance/multi_agent.py` (registry) plus `packages/bondfoundry_agent/.../a2a/router.py` (messaging). Cross-tenant A2A is denied at the gate (`Deny(TENANT_SCOPE_VIOLATION)`). Within a tenant, every A2A message writes a `MULTI_AGENT_MESSAGE` audit row; SoD applies (no agent can answer its own request).

## AIR-PREV-23 — Credential protection

**The risk.** An LLM that has read access to operational data can inadvertently surface credentials (API keys, bearer tokens) in tool args, model outputs, or audit payloads.

**How BondFoundry implements it.** `packages/bondfoundry_engine/.../governance/secret_scrubber.py` regex-sweeps every `request_payload` for AWS, Anthropic, generic `sk-…`, and JWT shapes. Hits redact + emit `CREDENTIAL_SCRUB` audit rows. Paired with `pii_redaction.py` for the broader PII set.

## AIR-DET-21 — Decision audit & explainability (Tier 3)

The headline detection mitigation. AIGF v2.0 specifies four tiers:

| Tier | What it requires |
|---|---|
| 0 | Zero retention |
| 1 | Decision + outcome captured |
| 2 | Full reasoning chain captured |
| 3 | Cryptographically tamper-evident + cross-session correlation |

BondFoundry targets **Tier 3**. The implementation is `packages/bondfoundry_engine/.../audit/chain.py`:

- Each `audit_events` row carries `prev_hash` + `row_hash`.
- `row_hash = sha256(prev_hash || canonical_json(row_minus_hashes))`.
- Tampering with any row breaks every downstream hash.
- Verification: `bondfoundry-finos verify-chain` walks the chain end-to-end in O(n) and reports the first divergence.

The construction works alongside Postgres `BEFORE UPDATE` / `BEFORE DELETE` triggers — even if an admin with direct DB access bypassed the triggers, the chain would still detect the tampering on the next verification pass.

Cross-session correlation comes from `correlation_id` (W3C `traceparent`) propagated across the full agent → MCP → tool → workers chain (Phase Q OpenTelemetry).
