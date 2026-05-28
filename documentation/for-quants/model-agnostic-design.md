---
description: Why the engine + policy gate + audit log don't depend on the LLM model choice.
---

# Model-agnostic design

The engine package (`bondfoundry_engine`), the policy gate (`bondfoundry_policy`), the audit log (`audit_events`), and the eval harness (`bondfoundry_eval`) have **zero dependency** on the LLM choice. Anthropic's Claude is the default agent runtime via `claude-agent-sdk`, but:

- You can wire any MCP-speaking agent runtime at `:8001` with the right `X-Actor-Id` + `X-Tenant-Id` headers and inherit the full governance stack.
- The eval harness scores responses by tool-call shape + response substring; it doesn't care what model produced them.
- The policy gate is a pure function over duck-typed contexts; no model API in sight.

What's Claude-specific (currently): the agent loop in `bondfoundry_agent.agent.loop` and the system-prompt skill format. Swapping these is the natural extension point if you bring a different runtime.
