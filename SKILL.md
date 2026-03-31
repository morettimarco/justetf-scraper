---
name: justetf-scraper
description: >
  Scrapes ETF data from justETF.com for one or more ISINs using the
  justetf-scraping Python library (fix/etf-profile-bugs branch).
  Use this skill whenever the user wants to: look up ETF info by ISIN,
  fetch TER/fund size/performance/volatility data, compare a list of ETFs,
  build a portfolio overview table, export ETF data to CSV or JSON,
  or analyze an ETF watchlist. Triggers on any mention of "justETF",
  "ISIN", "ETF data", "TER", "fund size", "scrape ETF", or when the user
  pastes a list of ISINs and wants structured data about them.
---

# JustETF Scraper Skill

Scrapes ETF data from [justETF.com](https://www.justetf.com) via the
[`justetf-scraping`](https://github.com/patjlm/justetf-scraping/tree/fix/etf-profile-bugs)
library (using the `fix/etf-profile-bugs` branch — NOT the main branch which has a known bug).

## Installation

The script auto-installs if missing, but you can also install manually:

```bash
pip install git+https://github.com/patjlm/justetf-scraping.git@fix/etf-profile-bugs --break-system-packages
```

## Main script

`scripts/scrape_etfs.py` — the primary workhorse.

### Quick reference

```bash
# Single ISIN (table output)
python scripts/scrape_etfs.py IE00BKM4GZ66

# Multiple ISINs
python scripts/scrape_etfs.py IE00BKM4GZ66 LU1681040223 IE000KXCEXR3

# From file, export CSV
python scripts/scrape_etfs.py --file isins.txt --output etfs.csv

# JSON output
python scripts/scrape_etfs.py IE00BKM4GZ66 --format json

# Full profile mode (slower, adds top holdings, countries, sectors)
python scripts/scrape_etfs.py IE00BKM4GZ66 --profile --expand

# Adjust request delay to be polite (default 0.3s)
python scripts/scrape_etfs.py --file isins.txt --delay 0.5
```

### Modes

| Mode | Function called | Speed | Extra fields |
|------|----------------|-------|-------------|
| Default (overview) | `load_overview(isin=...)` | Fast | Returns/volatility/drawdown stats |
| `--profile` | `get_etf_overview(...)` | Medium | Index, fund domicile, investment focus |
| `--profile --expand` | `get_etf_overview(..., expand_allocations=True)` | Slower | Full country/sector breakdown, top holdings |

### Key output fields (overview mode)

| Field | Description |
|-------|-------------|
| `isin` | ISIN |
| `name` | Full fund name |
| `ter` | Total Expense Ratio (%) |
| `size_m` | AUM in millions EUR |
| `currency` | Fund currency |
| `dividends` | Accumulating / Distributing |
| `replication` | Full replication / Sampling / Swap |
| `number_of_holdings` | # holdings |
| `yesterday_pct` ... `last_5y_pct` | Performance periods |
| `ytd_2025_pct`, `ytd_2024_pct`, ... | Calendar year returns |
| `vol_1y`, `vol_3y` | Annualised volatility |
| `max_drawdown_1y`, `max_drawdown_5y` | Max drawdown |
| `return_per_risk_1y` | Sharpe-like ratio |
| `domicile` | Fund domicile country |
| `hedged` | Currency hedged? |
| `inception_date` | Fund inception date |

### Extra fields in `--profile` mode

| Field | Description |
|-------|-------------|
| `index` | Tracked index name |
| `investment_focus` | Asset class / region / theme |
| `fund_provider` | Provider/issuer name |
| `strategy_risk` | Long-only / short+leveraged |
| `sustainability` | ESG flag |
| `top_holdings` | List of top 5 holdings (name, %, ISIN) |
| `countries` | Top 5 country allocations |
| `sectors` | Top 5 sector allocations |

## Python API usage (inline)

When the user wants inline results without a subprocess, use this pattern:

```python
from justetf_scraping import get_etf_overview, load_overview, load_chart
import time

# Overview stats (fast, lightweight)
df = load_overview(isin="IE00BKM4GZ66")
row = df.iloc[0]

# Full profile (no live quote, no gettex)
data = get_etf_overview("IE00BKM4GZ66", include_gettex=False, expand_allocations=False)

# Historical chart (EUR, full history)
chart = load_chart("IE00BKM4GZ66", currency="EUR")
```

**Important:** Always use `include_gettex=False` — the gettex WebSocket endpoint
blocks in server/container environments and raises 403 Forbidden.

## Workflow for a list of ISINs

When the user provides ISINs and wants a table or spreadsheet:

1. Write ISINs to `/tmp/isins.txt` (one per line)
2. Run `python scripts/scrape_etfs.py --file /tmp/isins.txt --format csv --output /tmp/etfs.csv`
3. Display a summary table inline using `--format table`
4. If the user wants a file, present `/tmp/etfs.csv`

For a richer output (with holdings, sectors, countries), add `--profile --expand` —
but warn the user it will be slower (~1-2s per ETF).

## Notes & gotchas

- **Rate limiting:** justETF may throttle aggressive requests. Default 0.3s delay
  is usually fine; use `--delay 1.0` if you see connection errors.
- **US-domiciled ETFs (e.g. US79466L3024):** May have limited data vs. UCITS ETFs.
- **`expand_allocations=True`:** Makes extra AJAX calls; use only when country/sector
  detail is specifically needed.
- **gettex WebSocket:** Always disabled (include_gettex=False) in non-interactive
  environments — the endpoint returns 403 outside browser context.
- **Library branch:** Always install from `fix/etf-profile-bugs`, never `main`.
