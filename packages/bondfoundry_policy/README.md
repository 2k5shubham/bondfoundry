# bondfoundry-policy

The BondFoundry policy gate — the single pure-function chokepoint every state-changing tool call passes through.

`evaluate(action, op, actor, account_codes, rationale, config) -> Decision` returns one of:

- `Allow()` — the caller proceeds with the mutation
- `RequireHumanApproval(clause)` — surface an approval envelope; LLM cannot proceed
- `Deny(clause)` — hard block; write a `POLICY_VIOLATION` audit row

Every `clause` carries the verbatim rule text plus a JSON-pointer source location so auditors can replay any decision against the policy file.

Zero runtime dependencies beyond stdlib + `pyyaml` for the loader. Designed to be embedded into any workflow package that needs the same governance shape.

See [`/documentation/concepts/the-policy-gate.md`](../../documentation/concepts/the-policy-gate.md).
