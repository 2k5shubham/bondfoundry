---
description: Why BondFoundry treats MCP as a process boundary, not a network convenience.
---

# MCP as contract

A common shortcut: import the engine package directly into the agent process and call functions. It's fast — and it dissolves the trust boundary. Once the agent process has Python-level access to the engine's repositories, the LLM-actor abstraction is a polite fiction.

BondFoundry deliberately runs the agent in a separate process from the engine, with **MCP HTTP as the only access path**:

- Identity travels on the transport (`X-Actor-Id` header), not the payload. The LLM cannot forge it.
- Tool args are typed by the MCP schema. Adding a privileged arg requires editing the server, not the agent's prompt.
- Network failures fail closed. A poisoned session is invalidated and the next call recreates it.
- Adopters can swap the agent runtime (a different LLM, a non-Claude framework) without re-deriving the trust boundary.

The cost is two processes + HTTP latency. We accept that cost because the alternative leaks the gate.
