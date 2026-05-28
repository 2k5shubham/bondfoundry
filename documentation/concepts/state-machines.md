---
description: Pending-approval state machine and trade lifecycle.
---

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
