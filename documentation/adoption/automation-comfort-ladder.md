---
description: How to step up trader trust in the agent over time — from read-only to autonomous T1 writes.
---

# Automation comfort ladder

Step up in five rungs; don't skip:

1. **Read only.** T0 tools, viewer role. Agent answers pricing/risk questions; never writes.
2. **T1 with manager approval.** Trader role can enable curve ingestion and EOD generation, but each run is reviewed for the first week.
3. **T1 autonomous.** After clean week, T1 tools run without manager review. Audit feed remains the safety net.
4. **T2 below-threshold.** `create_trade` auto-confirms below `materiality_usd`. Materiality starts low and ratchets up.
5. **T2 above-threshold.** Larger trades still HITL; only the materiality bar moves.

T3 never auto-confirms. Dual-HITL forever.
