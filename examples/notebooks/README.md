# BondFoundry Example Notebooks

Interactive Jupyter notebooks demonstrating BondFoundry's capabilities.

## Notebooks

| Notebook | Description |
|----------|-------------|
| `desk_quickstart.ipynb` | The desk toolkit: price a bond, key-rate DV01, scenarios, a policy-gate dry run, and a batch risk export to Excel |
| `pricing_and_risk.ipynb` | Bond pricing, risk metrics (DV01, duration), and scenario analysis |
| `curve_analytics.ipynb` | Yield curve construction, interpolation, shifts, and visualization |

## Setup

From the repository root:

```bash
uv sync --all-extras --all-packages          # includes openpyxl, used by desk_quickstart
uv run --with jupyter --with matplotlib jupyter lab examples/notebooks
```

Jupyter and matplotlib are not project dependencies, so `uv run --with` adds them for
the session. Open a notebook and run the cells in order. `desk_quickstart.ipynb` writes
`desk_risk.xlsx` next to the notebook; it is git-ignored.

To run all three headless, as CI does:

```bash
uv run --with nbconvert --with ipykernel --with matplotlib jupyter nbconvert \
  --to notebook --execute --output-dir /tmp examples/notebooks/*.ipynb
```

## Requirements

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- No database, Docker or API key

## Topics Covered

### Pricing and Risk Notebook

- **Cashflow Generation**: View coupon schedules for different frequencies
- **Bond Pricing**: Clean/dirty price calculation using yield curves
- **Yield to Maturity**: Newton-Raphson solver for YTM
- **Risk Metrics**: DV01, modified duration, convexity
- **Scenario Analysis**: Parallel shifts, twist, butterfly
- **Day Count Conventions**: ACT/ACT, 30/360, ACT/360, ACT/365

### Curve Analytics Notebook

- **Curve Construction**: Using MockCurveProvider and custom curve building
- **Rate Interpolation**: Linear interpolation between curve points
- **Curve Transformations**: Parallel shifts, steepening scenarios
- **Cross-Currency Comparison**: Comparing curves across currencies
- **Forward Rate Calculation**: Computing implied forward rates
- **Visualization**: Plotting yield curves and scenarios

## Adding New Notebooks

When creating new notebooks:

1. Use clear markdown headers for sections
2. Include setup code at the top
3. Add explanatory comments
4. Test all cells run without errors
5. Update this README with the new notebook
