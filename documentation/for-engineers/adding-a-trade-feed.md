---
description: Wiring an OMS feed into BondFoundry's create_trade tool.
---

# Adding a trade feed

Use `create_trade` as the template. Two patterns:

## Push (OMS sends to BondFoundry)

OMS calls the engine REST `/api/v1/trades` (planned: REST tool). HITL routing happens automatically. The agent is informed via the audit feed.

## Pull (BondFoundry polls OMS)

A fastworker job pulls new trades on a schedule and calls `create_trade` with `actor_id = engine:scheduler`. Above-materiality trades route to HITL; an operator confirms via the workspace.

For high-volume desks, prefer push — pull introduces latency between OMS booking and HITL surface. For batch-style desks (EOD ingestion), pull is simpler.

FIX 4.4 gateway is on the v1.0 path (M9).
