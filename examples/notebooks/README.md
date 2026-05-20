# BondFoundry Example Notebooks

Interactive Jupyter notebooks demonstrating BondFoundry's capabilities.

## Notebooks

| Notebook | Description |
|----------|-------------|
| `pricing_and_risk.ipynb` | Bond pricing, risk metrics (DV01, duration), and scenario analysis |
| `curve_analytics.ipynb` | Yield curve construction, interpolation, shifts, and visualization |

## Setup

1. Install dependencies:
   ```bash
   uv sync --all-extras
   ```

2. Start Jupyter:
   ```bash
   uv run jupyter notebook
   ```

3. Open a notebook and run cells sequentially.

## Requirements

- Python 3.11+
- BondFoundry installed (`uv sync`)
- Jupyter (`uv run pip install jupyter` if not included)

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
