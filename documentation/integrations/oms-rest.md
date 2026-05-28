---
description: Generic REST OMS adapter pattern.
---

# OMS — REST

For OMS systems with REST APIs (or push webhooks):

- **Push.** OMS sends new trades to BondFoundry's REST `/api/v1/trades` or directly invokes the MCP `create_trade` tool.
- **Pull.** A fastworker job polls the OMS on a schedule, calls `create_trade` for each new row. Use `engine:scheduler` as the actor; HITL routing for above-materiality.

Adopters typically write a thin Python adapter in `integrations/oms_adapters/<vendor>.py` that translates the vendor's response shape into BondFoundry's `create_trade` args.
