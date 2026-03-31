# justetf-scraper

An agent skill that scrapes ETF data from [justETF.com](https://www.justetf.com) for one or more ISINs, using the [`justetf-scraping`](https://github.com/patjlm/justetf-scraping/tree/fix/etf-profile-bugs) Python library.

## What it does

- Fetch TER, fund size, performance, and volatility data for any ISIN
- Compare multiple ETFs in a table
- Export results to CSV or JSON
- Full profile mode with holdings, sectors, and country breakdowns

## Installation

```bash
npx skills add morettimarco/justetf-scraper
```

## Usage

```bash
# Single ISIN (table output)
python scripts/scrape_etfs.py IE00BKM4GZ66

# Multiple ISINs
python scripts/scrape_etfs.py IE00BKM4GZ66 LU1681040223 IE000KXCEXR3

# From file, export CSV
python scripts/scrape_etfs.py --file isins.txt --output etfs.csv

# Full profile mode (adds holdings, countries, sectors)
python scripts/scrape_etfs.py IE00BKM4GZ66 --profile --expand
```

## Scripts

- `scripts/scrape_etfs.py` — primary scraper with overview and profile modes
- `scripts/bulk_lookup.py` — bulk ISIN lookup via `get_etf_overview`

## Requirements

The scripts auto-install the library on first run. To install manually:

```bash
pip install git+https://github.com/patjlm/justetf-scraping.git@fix/etf-profile-bugs
```

> **Note:** Always use the `fix/etf-profile-bugs` branch — the `main` branch has a known bug.
