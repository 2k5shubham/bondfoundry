---
description: Why BondFoundry ships the policy chokepoint openly instead of behind a vendor wall.
---

# Why open source

Commercial buy-side AI platforms keep their **policy gate** — the chokepoint that enforces SoD, materiality routing, HITL, and audit — closed. It's their compliance moat. The result: no neutral reference for "how to put an AI agent in your fixed-income stack and survive the model risk review."

BondFoundry exists to be that reference. The policy gate is a pure function (`bondfoundry_policy.gate.evaluate`); the audit log is an append-only Postgres table; the eval harness is a CLI you can run in your own CI. Adopters can read every line, audit every clause, and extend the gate for their own jurisdiction without asking a vendor for a roadmap slot.

We license the whole stack MIT so the gate's reach is not constrained by GPL viral provisions. Pay-to-deploy is the wrong economic model for a control plane.
