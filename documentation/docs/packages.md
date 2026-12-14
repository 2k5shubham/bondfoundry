# Python packages

BondFoundry is built as eight packages plus a metapackage. Each is
import-safe on its own. All packages require Python ≥ 3.12 and are
released under MIT.

**They are not installable from PyPI yet.** Only `bondfoundry` and
`bondfoundry-finos` 0.3.0 were uploaded, and both depend on packages that
were not, so the `pip install` commands below fail until a working release
is published ([#4](https://github.com/esploro-group/bondfoundry/issues/4)).
For now, install from a clone:

```bash
git clone https://github.com/esploro-group/bondfoundry
cd bondfoundry
uv sync --all-extras --all-packages
```

| Package | What it gives you | Install |
|---|---|---|
| [`bondfoundry`](https://pypi.org/project/bondfoundry/) | **Metapackage** — installs all eight below. | `pip install bondfoundry` |
| [`bondfoundry-policy`](https://pypi.org/project/bondfoundry-policy/) | Pure-function policy gate (Allow / RequireHumanApproval / Deny). Zero runtime deps beyond `pyyaml`. | `pip install bondfoundry-policy` |
| [`bondfoundry-authlib`](https://pypi.org/project/bondfoundry-authlib/) | FastAPI auth — header-trust plus OIDC plus signed-cookie sessions. | `pip install bondfoundry-authlib` |
| [`bondfoundry-engine`](https://pypi.org/project/bondfoundry-engine/) | Fixed-income pricing, risk, curves, trades, positions, MCP server. | `pip install bondfoundry-engine` |
| [`bondfoundry-agent`](https://pypi.org/project/bondfoundry-agent/) | Claude-backed Bond Quant Analyst service that drives the engine over MCP. | `pip install bondfoundry-agent` |
| [`bondfoundry-eval`](https://pypi.org/project/bondfoundry-eval/) | Four-dimension eval harness (accuracy / policy / robustness / latency). | `pip install bondfoundry-eval` |
| [`bondfoundry-finos`](https://pypi.org/project/bondfoundry-finos/) | FINOS AIGF v2.0 CLI — mapping, coverage, evidence-pack, submission render, badges. | `pip install bondfoundry-finos` |
| [`bondfoundry-fix`](https://pypi.org/project/bondfoundry-fix/) | FIX 4.4 acceptor for buy-side OMS integration. | `pip install bondfoundry-fix` |
| [`bondfoundry-notifications`](https://pypi.org/project/bondfoundry-notifications/) | Slack and Teams webhook dispatcher for governance audit events. | `pip install bondfoundry-notifications` |
