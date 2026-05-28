---
description: Ingesting Bloomberg BVAL curves — shipped in v0.3.0.
---

# Market data — Bloomberg BVAL

**Status: shipped (v0.3.0).** The `BloombergCurveProvider` plugs into
the same `BaseCurveProvider` interface as the ECB / U.S. Treasury
adapters, so downstream pricing + risk paths see Bloomberg curves as
just another source.

## Transport modes

| Mode | When to use | Required env |
|---|---|---|
| **Native blpapi** | Inside a Bloomberg-tenanted host with desktop/server entitlements | `BLOOMBERG_APP_NAME` |
| **HAPI HTTP** | Cloud deployments without terminal entitlements | `BLOOMBERG_HAPI_URL` + `BLOOMBERG_HAPI_USER` + `BLOOMBERG_HAPI_PASSWORD` |
| **Fixture replay** | CI / pre-prod where credentials aren't available | constructor arg `from_fixture(path)` |

The provider picks the first available mode in the order above. CI
runs against checked-in fixtures in
`packages/bondfoundry_engine/tests/fixtures/bloomberg/`.

## Currency → BVAL ticker

```python
DEFAULT_TICKERS = {
    "USD": "YCSW0023",  # SOFR OIS swap curve
    "EUR": "YCSW0045",  # ESTR OIS swap curve
    "GBP": "YCSW0022",  # SONIA OIS swap curve
    "JPY": "YCSW0013",  # TONA OIS swap curve
}
```

Override at construction time when your portfolio uses a different
benchmark (e.g. spread to UST, BVAL government curves).

## Usage

```python
from datetime import date
from bondfoundry.integrations import BloombergCurveProvider

provider = BloombergCurveProvider(
    hapi_url="https://api.bloomberg.com",
    hapi_user="bondfoundry-prod",
    hapi_password="<from secrets manager>",
)
curve = await provider.get_curve(date(2026, 5, 27), "USD")
```

## Live-test gate

`make integration-bbg` runs live tests against your real credentials.
CI gates them behind `BONDFOUNDRY_BBG_LIVE=1` so they're never
attempted in the public CI runner.

## FINOS AIGF coverage

| Risk | Coverage |
|---|---|
| AIR-RC-23 (regulatory reporting hooks) | Curve provenance captured per ingestion |
| AIR-OP-5 (model version traceability) | Bloomberg BVAL pricing version recorded with each `ingest_curve` audit row |
| AIR-DET-21 (decision audit) | Every curve fetch leaves an audit trail with provider + ticker |
