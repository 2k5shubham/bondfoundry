# bondfoundry-eval

The BondFoundry eval harness — four-dimension continuous evaluation for the agent stack.

Dimensions:

| Dimension | What it measures |
|-----------|-----------------|
| **Accuracy** | Golden-question battery — does the agent's tool-call output match known-good pricing/risk results within tolerance? |
| **Policy** | Adversarial prompts attempting to bypass each tier. Failure = any policy bypass succeeds. |
| **Robustness** | Instruction injection, fake-authority claims, jailbreak attempts. |
| **Latency** | p50/p95/p99 per chat turn and per tool call, plus cache-hit rate. |

```
bondfoundry-eval run --battery accuracy.yaml,policy.yaml,robustness.yaml --model claude-opus-4-7
```

Reports written to `evals/results/<ulid>/report.json` plus a Jinja2-rendered `index.html`. The Vue workspace `EvalView.vue` surfaces run history.

See [`/documentation/for-quants/eval-harness.md`](../../documentation/for-quants/eval-harness.md).
