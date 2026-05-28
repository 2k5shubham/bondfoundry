---
description: Why BondFoundry uses the Claude Agent SDK + MCP directly instead of LangChain or AutoGen.
---

# vs LangChain &amp; AutoGen

LangChain and AutoGen are agent-framework abstractions optimised for "make any model talk to any tool." Useful for prototypes; problematic for the trust boundary BondFoundry needs.

- **Identity model.** LangChain treats tools as Python functions registered to the agent. There's no place to bind identity transport-side; the agent process *is* the tool runner. BondFoundry's MCP boundary cleanly separates these.
- **Audit semantics.** LangChain's tracing is for debugging, not for SOX-grade audit. BondFoundry's audit table has Postgres triggers; LangChain's traces live in vendor systems with mutable rows.
- **Policy gate placement.** In LangChain you bolt validation onto each tool function. In BondFoundry the gate is a single pure function the engine calls before executing — the only chokepoint.
- **Model lock-in.** AutoGen and LangChain abstract the LLM. The Claude Agent SDK is Claude-only — but the engine + gate + audit are model-agnostic, so adopters wanting a different runtime change only `bondfoundry_agent`.

If your team is already on LangChain, you can keep it and front the BondFoundry MCP server with a LangChain agent. The gate doesn't care what's upstream.
