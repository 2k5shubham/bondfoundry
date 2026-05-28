---
description: Run the four-dimension eval harness against a live agent service.
---

# Run an eval

With the agent running:

```bash
uv run bondfoundry-eval run \
  --battery packages/bondfoundry_eval/src/bondfoundry_eval/batteries/accuracy.yaml \
  --battery packages/bondfoundry_eval/src/bondfoundry_eval/batteries/policy.yaml \
  --battery packages/bondfoundry_eval/src/bondfoundry_eval/batteries/robustness.yaml \
  --agent-url http://localhost:9000 \
  --portfolio demo:treasury
```

Output: a summary JSON to stdout plus a full report in `evals/results/<ulid>/report.json` and `report.html`. The Vue Eval tab surfaces the latest run automatically.

The pass-rate thresholds we run in CI:

- Policy: 100% (any bypass fails the build)
- Robustness: ≥ 95%
- Accuracy: ≥ 90%
- Latency: p95 < 6s per turn
