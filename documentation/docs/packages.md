# Python packages

BondFoundry is published to PyPI as eight independently installable
packages plus a metapackage. Pick what you need; each is import-safe
on its own. All packages require Python ≥ 3.12 and are released under
MIT.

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
