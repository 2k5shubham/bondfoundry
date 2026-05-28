# bondfoundry-fix

FIX 4.4 acceptor for BondFoundry. Buy-side OMSs (FlexTrade, Charles River,
Bloomberg AIM, in-house systems) connect over FIX to submit
`NewOrderSingle (D)` and receive `ExecutionReport (8)` flowback. Each
FIX session maps to a BondFoundry `(tenant_id, portfolio_id, fix-actor-id)`
so orders submitted via FIX hit the same policy gate, hash-chained audit,
and HITL queue as orders proposed by the agent.

## Why a separate package

The acceptor is opt-in. Adopters who don't need FIX shouldn't pay the
quickfix / simplefix dependency cost or expose the additional port.
`bondfoundry-engine` doesn't depend on `bondfoundry-fix`; the FIX
gateway is a peer service that talks MCP back to the engine, exactly
like the agent does.

## Quick start

```yaml
# config/fix-sessions.yaml
sessions:
  - sender_comp_id: "OMS01"
    target_comp_id: "BONDFOUNDRY"
    tenant_id: demo
    portfolio_id: demo:treasury
    fix_actor_id: engine:fix:oms01
    allowed_tools: [create_trade]
```

```bash
BONDFOUNDRY_MCP_URL=http://localhost:9000 \
BONDFOUNDRY_FIX_PORT=9876 \
BONDFOUNDRY_FIX_SESSIONS=config/fix-sessions.yaml \
uv run bondfoundry-fix-acceptor
```

## Wire-format walkthrough

See `documentation/integrations/oms-fix.md`.

## What's covered

- `Logon (A)` / `Logout (5)` / `Heartbeat (0)` / `TestRequest (1)` — session admin
- `NewOrderSingle (D)` — booked via `create_trade`; above-materiality orders return
  `ExecutionReport (PendingNew)` with HITL flowback
- `OrderCancelRequest (F)` — handled as a policy-gated cancel
- `ExecutionReport (8)` — flowback for fills, rejections, cancellations
- `BusinessMessageReject (j)` — for schema violations / unknown fields
