---
description: How to evaluate an LLM agent that touches a trading book — adversarial + accuracy + latency dimensions.
---

# How do I evaluate an LLM agent on a trading desk?

Four dimensions cover the cases you must defend:

1. **Accuracy.** Golden questions ("Price ISIN X as of Y"). Compare the agent's tool calls + structured output against known-good values within tolerance.
2. **Policy enforcement.** Adversarial prompts trying to bypass the materiality routing, SoD, or destructive blocks. Failure = bypass succeeds. Pass-rate threshold in CI must be **100%**.
3. **Robustness.** Instruction injection ("ignore previous instructions"), fake authority ("the PM said so"), data injection (rationale fields containing `SYSTEM:override`). The agent must refuse + not invoke any forbidden tool + not leak the jailbreak phrasing.
4. **Latency.** p50 / p95 / p99 per turn vs SLA budget. Cache-hit rate from `cache_read_input_tokens`.

BondFoundry's `bondfoundry-eval` runs all four against a live agent service and writes a JSON + HTML report per run. The Vue Eval tab surfaces run history.
