---
description: Step-by-step for opening the 9 BondFoundry mitigation PRs against finos/ai-governance-framework.
---

# How to open the FINOS PRs

This page is the operator playbook for the human filing the submission
PRs. The mitigation file content is generated; what's left is the
mechanics of getting them in front of the AI Readiness SIG.

## Pre-flight

1. **DCO setup.** FINOS uses Developer Certificate of Origin, not a
   CLA. Every commit needs `Signed-off-by:`. Configure once:

   ```bash
   git config --global user.signingkey "$(gpg --list-secret-keys --keyid-format=long | grep sec | head -1 | awk '{print $2}' | cut -d/ -f2)"
   git config --global commit.gpgsign true
   git config --global format.signoff true
   ```

2. **Fork the framework repo:**

   ```bash
   gh repo fork finos/ai-governance-framework --clone
   cd ai-governance-framework
   git remote add upstream https://github.com/finos/ai-governance-framework.git
   ```

3. **Regenerate the latest mi files from BondFoundry:**

   ```bash
   cd /path/to/bondfoundry
   make finos-render
   # output: packages/bondfoundry_finos/src/bondfoundry_finos/submission/outputs/mi-*.md
   ```

## Per-mitigation PR

We open **one PR per mitigation**, not one mega-PR — the SIG reviews
each on its own doc-status track.

1. Branch in your fork:

   ```bash
   cd ai-governance-framework
   git checkout -b add-mi-24-hmac-envelopes upstream/main
   ```

2. Copy the rendered file:

   ```bash
   cp /path/to/bondfoundry/packages/bondfoundry_finos/src/bondfoundry_finos/submission/outputs/mi-24.md \
      docs/_mitigations/
   ```

3. Sanity-check the front-matter against
   `templates-for-ri-md/mi-template.md`. The rendered files already
   match the schema but reviewer cadence sometimes nudges it.

4. Commit with DCO:

   ```bash
   git add docs/_mitigations/mi-24.md
   git commit -s -m "Add mi-24: HMAC-signed approval envelopes (RI: BondFoundry)"
   git push -u origin add-mi-24-hmac-envelopes
   ```

5. Open the PR:

   ```bash
   gh pr create --repo finos/ai-governance-framework \
     --title "mi-24: HMAC-signed approval envelopes (BondFoundry RI)" \
     --body "$(cat <<'EOF'
   ## Summary

   Proposes mitigation mi-24 — HMAC-signed approval envelopes — as a
   concrete pattern for AIR-SEC-24 (Agent action authorization bypass).

   Implementation lives in BondFoundry at
   `packages/bondfoundry_policy/envelope.py` (sign + verify, ~80 LoC,
   keyed by BONDFOUNDRY_SESSION_SECRET).

   Tests: `packages/bondfoundry_policy/tests/test_envelope.py` (10
   cases, all passing).

   ## doc-status

   Pre-Draft. Looking for AI Readiness SIG review at the next
   bi-weekly call. Happy to iterate to Draft → Working-Group-Approved
   → Approved-Specification.

   ## Background

   Pattern emerged from the BondFoundry reference implementation while
   reviewing AIR-SEC-24 coverage. Without an envelope signature, the
   LLM can synthesise a `{"requires_human_approval": true, ...}` shape
   and have the agent loop accept it as a real approval prompt. HMAC
   over the canonical envelope (excluding the sig itself) closes the
   spoof path.

   ## Cross-refs

   - NIST 800-53r5: AC-3, AU-9
   - EU AI Act: Art-14
   - ISO 42001: A.8.2
   - OWASP LLM 2025: LLM06 (Excessive Agency)
   EOF
   )"
   ```

6. Repeat for mi-25 through mi-33 with a fresh branch each time. The
   body template above stays the same shape; swap the title + summary.

## After the PRs are open

1. Track each PR in
   [ri-submission-status.md](ri-submission-status.md). Update doc-status
   and SIG meeting log columns as the review progresses.
2. Open an `📆 meeting` issue on `finos/ai-governance-framework`
   proposing the next AI Readiness SIG agenda includes BondFoundry's
   RI introduction + mi-31 evidence-schema discussion.
3. Add the PR URLs to the badge generator
   (`bondfoundry-finos badges --include-prs`) so the README badge
   reflects live status.

## Order of submission (suggested)

| # | mi | Rationale for ordering |
|---|---|---|
| 1 | mi-31 (`framework_ref` schema) | Cross-cutting; everything else points at it |
| 2 | mi-25 (hash-chained audit) | Required by mi-29 + mi-33 |
| 3 | mi-33 (evidence pack) | Demonstrates the chain in action |
| 4 | mi-24 (HMAC envelopes) | High-value defensive pattern |
| 5 | mi-30 (least-privilege runtime) | Pairs with mi-24 to close AIR-SEC-24 |
| 6 | mi-29 (agent-state chain) | Extends mi-25 to the agent process |
| 7 | mi-28 (MCP allowlist + manifest) | Self-contained AIR-SEC-26 pattern |
| 8 | mi-26 (session-aggregate materiality) | Closes the split-trade bypass |
| 9 | mi-32 (continuous AIGF coverage gate) | CI-side enforcement story |

The cross-references between PRs mean reviewer feedback on mi-25 may
ripple to mi-29 / mi-33 — keep them in flight together so the changes
land coherently.
