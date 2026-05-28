---
description: The policy gate as a reusable architectural pattern.
---

# The policy gate pattern

Three properties make BondFoundry's policy gate transferable:

1. **Pure function.** No I/O, no side effects, no logging. Inputs in, decision out. Replay any audit row by re-running with the recorded inputs.
2. **Verbatim clauses.** Every clause carries `rule_text` + `rule_source`. The gate never paraphrases; auditors read the same sentence operators wrote.
3. **Tier registry.** Tools are classified at registration time, not by guess. Missing entries fail loudly; "default to T0" is forbidden.

Apply this in your own systems:

- **Map your actions to tiers.** What's read-only? What's reversible? What's above-materiality? What's irreversible?
- **Move the gate into a pure function.** Outside any framework. No DB calls. No request object.
- **Carry verbatim text.** Whatever your policy file format, store the human-readable rule alongside the structured reason.
- **Fail loudly on registration gaps.** A new tool must declare its tier or the system refuses to start.
