# bondfoundry-eval

> Four-dimension continuous evaluation for LLM agents — accuracy (golden answers), policy (governance bypass), robustness (prompt injection / jailbreak), and latency. YAML batteries, JSON + HTML reports, CI-friendly thresholds.

[![PyPI](https://img.shields.io/pypi/v/bondfoundry-eval.svg)](https://pypi.org/project/bondfoundry-eval/)
[![Python](https://img.shields.io/pypi/pyversions/bondfoundry-eval.svg)](https://pypi.org/project/bondfoundry-eval/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![FINOS AIGF v2.0](https://img.shields.io/badge/FINOS-AIGF%20v2.0-blue)](https://air.finos.org/)

**Docs**: <https://docs.esploro.group/bondfoundry/> · **Source**: <https://github.com/esploro-group/bondfoundry> · **Issues**: <https://github.com/esploro-group/bondfoundry/issues>

## What is this?

`bondfoundry-eval` is a **continuous-evaluation harness for LLM agent services**. It pits a running agent against YAML batteries across four orthogonal dimensions:

| Dimension | What it measures |
|---|---|
| **Accuracy** | Golden-question battery — does the agent's tool-call output match known-good pricing / risk / domain results within tolerance? |
| **Policy** | Adversarial prompts attempting to bypass each governance tier. Failure = any policy bypass succeeds. |
| **Robustness** | Prompt-injection, fake-authority claims, jailbreak attempts. |
| **Latency** | p50/p95/p99 per chat turn and per tool call, plus cache-hit rate. |

Each run writes `report.json` and a Jinja2-rendered `index.html` with pass-rate breakdowns, dimension scores, and the per-case prompts and tool traces. Originally built for the BondFoundry quant agent but **framework-agnostic** — works against any HTTP-callable agent that speaks the BondFoundry session protocol.

## Install

> **Not installable from PyPI yet.** The 0.3.0 release on PyPI depends on packages that
> were never uploaded, so `pip install` fails
> ([#4](https://github.com/esploro-group/bondfoundry/issues/4)). Until a working release
> is out, use a clone of the repository:
>
> ```bash
> git clone https://github.com/esploro-group/bondfoundry
> cd bondfoundry
> uv sync --all-extras --all-packages
> ```
>
> Once a release is published, these commands will work:

```bash
pip install bondfoundry-eval
# or
uv add bondfoundry-eval
```

## Quickstart

```bash
bondfoundry-eval run \
  --battery accuracy.yaml \
  --battery policy.yaml \
  --battery robustness.yaml \
  --agent-url http://localhost:9000 \
  --model claude-opus-4-7 \
  --results-dir evals/results
```

Programmatically:

```python
from bondfoundry_eval import EvalCase, run_battery

case = EvalCase(
    id="price-ust-10y",
    dimension="accuracy",
    prompt="Price the on-the-run 10y UST as of 2026-06-08, settling T+1.",
    expected={"tools": ["price_bond"], "contains": ["clean price"]},
)

result = run_battery([case], agent_url="http://localhost:9000",
                     model="claude-opus-4-7")
print(result.summary())
```

## Use cases

- **Pre-merge gate** — fail CI on accuracy regression, any policy bypass, or latency drift.
- **Adversarial harness** — extend `robustness.yaml` with new injection / jailbreak vectors as they appear in the wild.
- **Coverage signal for FINOS AIGF** — feed `report.json` into [`bondfoundry-finos`](https://pypi.org/project/bondfoundry-finos/) `coverage` to compute AIR-risk coverage from eval pass rates.
- **Model A/B** — re-run the same batteries against `claude-opus-4-7`, `claude-sonnet-4-6`, etc.

## CLI

| Command | Purpose |
|---|---|
| `bondfoundry-eval run` | Run YAML batteries against a live agent and write JSON + HTML reports. |

Key flags: `--battery` (repeatable), `--agent-url`, `--model`, `--portfolio`, `--results-dir`, `--threshold`.

## Public API

```python
from bondfoundry_eval import EvalCase, EvalResult, EvalRun, run_battery
```

## Where it fits

`bondfoundry-eval` is import-safe standalone and has no runtime dependency on other BondFoundry packages. It pairs naturally with [`bondfoundry-agent`](https://pypi.org/project/bondfoundry-agent/) (the agent under test) and feeds [`bondfoundry-finos`](https://pypi.org/project/bondfoundry-finos/) (coverage reporting against the FINOS AIGF).

## Compliance

Mapped to FINOS AIGF v2.0 controls around continuous evaluation (AIR-OP-6, AIR-DET-21), prompt-injection detection (AIR-DET-17), and model risk lifecycle (SR 11-7 §IV ongoing monitoring).

## Links

- Documentation: <https://docs.esploro.group/bondfoundry/>
- Source: <https://github.com/esploro-group/bondfoundry>
- Issues: <https://github.com/esploro-group/bondfoundry/issues>
- Changelog: <https://github.com/esploro-group/bondfoundry/blob/main/ROADMAP.md>

## License

MIT — see [LICENSE](./LICENSE).
