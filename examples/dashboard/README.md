# BondFoundry Dashboard

A simple, standalone HTML dashboard for monitoring BondFoundry portfolios and risk metrics.

## Features

- **Health Status**: Real-time API health monitoring
- **Portfolio Summary**: Position counts, market values, portfolios
- **Risk Metrics**: Portfolio DV01, average duration, scenario P&L
- **Yield Curve**: Visual representation of current yield curve
- **Data Tables**: Positions, instruments, and recent reports

## Usage

### Option 1: Open Directly

Simply open `index.html` in a web browser. Configure the API URL in the input field.

```bash
# Open in default browser (Linux)
xdg-open index.html

# Open in default browser (macOS)
open index.html
```

### Option 2: Serve with Python

```bash
# From this directory
cd examples/dashboard
python -m http.server 8080

# Then open http://localhost:8080
```

### Option 3: Serve with the API

Copy the dashboard to a static files directory and configure FastAPI to serve it:

```python
from fastapi.staticfiles import StaticFiles

app.mount("/dashboard", StaticFiles(directory="examples/dashboard", html=True))
```

## Configuration

- **API URL**: Default is `http://localhost:8000`. Change in the input field.
- **Auto-refresh**: Dashboard refreshes every 60 seconds automatically.
- **Manual refresh**: Click "Refresh All" or press Enter in the URL field.

## Requirements

- Modern web browser (Chrome, Firefox, Safari, Edge)
- BondFoundry API running and accessible
- CORS must be enabled if serving dashboard from different origin

## Enabling CORS

If the dashboard is served from a different origin than the API, add CORS middleware:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Or specific origins
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
```

## Screenshots

The dashboard displays:

```
+-------------------------------------------+
|  BondFoundry                    [Healthy] |
+-------------------------------------------+
| API URL: [http://localhost:8000] [Refresh]|
+-------------------------------------------+
| Portfolio Summary    | Risk Metrics       |
| - Positions: 15      | - DV01: $12,345    |
| - Market Value: $50M | - Duration: 4.5y   |
| - Instruments: 10    | - +100bp: -$123K   |
| - Portfolios: 3      | - -100bp: +$127K   |
+-------------------------------------------+
| Yield Curve (USD)                         |
| [Bar chart of rates by tenor]             |
+-------------------------------------------+
| Positions           | Instruments         |
| ISIN | Qty | MV     | ISIN | Cpn | Mat    |
+-------------------------------------------+
| Recent EOD Reports                        |
| Date | Portfolio | Type | MV | DV01       |
+-------------------------------------------+
```

## Customization

The dashboard is a single HTML file with embedded CSS and JavaScript. Modify as needed:

- **Colors**: Edit CSS variables in `:root`
- **Refresh interval**: Change `setInterval(refreshAll, 60000)`
- **Additional metrics**: Add new API calls and display elements
