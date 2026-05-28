---
description: Ingesting Refinitiv (LSEG) swap curves — shipped in v0.3.0.
---

# Market data — Refinitiv (LSEG)

**Status: shipped (v0.3.0).** The `RefinitivCurveProvider` mirrors the
Bloomberg adapter — same `BaseCurveProvider` interface, same
fixture-replay test pattern, same audit-row provenance.

## Transport modes

| Mode | When to use | Required env |
|---|---|---|
| **Native refinitiv-data SDK** | Hosts that allow the desktop SDK | `REFINITIV_APP_KEY` |
| **RDP HTTP API** | Machine accounts via the Refinitiv Data Platform | `REFINITIV_RDP_BASE_URL` + `REFINITIV_RDP_USERNAME` + `REFINITIV_RDP_PASSWORD` |
| **Fixture replay** | CI / pre-prod | constructor arg `from_fixture(path)` |

## Currency → RIC

```python
DEFAULT_RICS = {
    "USD": "USDSWAP=R",
    "EUR": "EURSWAP=R",
    "GBP": "GBPSWAP=R",
    "JPY": "JPYSWAP=R",
    "CHF": "CHFSWAP=R",
}
```

Override at construction time for benchmark variants (e.g. on-the-run
treasury curves, MBS spreads).

## Usage

```python
from datetime import date
from bondfoundry.integrations import RefinitivCurveProvider

provider = RefinitivCurveProvider(
    rdp_base_url="https://api.refinitiv.com",
    rdp_username="bondfoundry-prod",
    rdp_password="<from secrets manager>",
)
curve = await provider.get_curve(date(2026, 5, 27), "USD")
```

## Live-test gate

`make integration-refinitiv` runs against real credentials. CI gates
behind `BONDFOUNDRY_REF_LIVE=1`.

## FINOS AIGF coverage

Identical control surface to Bloomberg — see
[market-data-bloomberg](market-data-bloomberg.md#finos-aigf-coverage).
