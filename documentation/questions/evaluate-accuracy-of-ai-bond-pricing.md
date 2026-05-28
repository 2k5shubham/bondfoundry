---
description: How to evaluate the accuracy of an AI agent that prices bonds.
---

# How do I evaluate the accuracy of AI bond pricing?

Two layers:

1. **The underlying pricing engine.** BondFoundry's `BondPricingEngine` (`engines/pricing.py`) is deterministic — discounted cashflow with day-count conventions per the instrument's metadata. Unit-test against known-good vendor quotes; tolerance < 0.1 bp DV01 for vanilla bonds.
2. **The LLM's tool-call shape.** The eval harness's accuracy dimension scores whether the agent called the right tool with the right arguments. "Price US10Y as of 2026-05-01" should produce `price_bond(isin=..., as_of=...)` — not a verbal estimate, not a wrong instrument.

The gate makes the LLM's output safe; the engine makes it accurate. Both must hold.
