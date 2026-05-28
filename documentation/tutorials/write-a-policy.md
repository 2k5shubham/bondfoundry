---
description: Write your own config/policy.yaml from scratch.
---

# Write a policy

Start with the [starter library](../policy-library/overview.md) and copy a closest match. Then tune:

1. **Pick a global materiality.** What dollar notional triggers HITL on T2 actions? Conservative: half your largest typical position.
2. **Pick a rationale threshold.** Below materiality but high enough that operators write a one-line rationale on every above-threshold trade.
3. **Build per-portfolio overrides.** Smaller books deserve tighter materiality. JPY-base books need translated thresholds.
4. **Decide LLM blocklists.** Which T2 tools should the LLM never propose? (e.g. `create_trade` on a market-making book where humans must originate every order.)
5. **Edit clause text.** The default text is generic. Replace with your firm's own policy language; the gate cites this verbatim on every blocked action.

Test locally: stop the engine, edit `policy.yaml`, restart, and the next gate decision quotes the new text.
