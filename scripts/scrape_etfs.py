#!/usr/bin/env python3
"""
JustETF scraper — fetches ETF data for one or more ISINs and outputs
structured results as JSON (stdout) or CSV (file).

Usage:
    python scrape_etfs.py <ISIN> [<ISIN2> ...]
    python scrape_etfs.py --file isins.txt [--output etfs.csv] [--format json|csv|table]
    python scrape_etfs.py --overview [--asset-class class-equity] [--region World]

Options:
    --format json|csv|table     Output format (default: table if terminal, json otherwise)
    --output FILE               Write output to FILE instead of stdout
    --expand                    Fetch full country/sector breakdowns (slower)
    --chart ISIN                Print last-12m performance stats for given ISIN
    --file FILE                 Read ISINs from a text file (one per line)
    --delay SECONDS             Delay between requests (default: 0.3)
"""

import sys
import json
import time
import argparse
import csv
import io
from typing import Optional

def install_if_missing():
    try:
        import justetf_scraping
    except ImportError:
        import subprocess
        subprocess.check_call([
            sys.executable, "-m", "pip", "install",
            "git+https://github.com/patjlm/justetf-scraping.git@fix/etf-profile-bugs",
            "--break-system-packages", "-q"
        ])

install_if_missing()

from justetf_scraping import get_etf_overview, load_overview, load_chart


def scrape_isin(isin: str, expand: bool = False, delay: float = 0.3) -> dict:
    """Fetch full ETF profile for a single ISIN."""
    data = get_etf_overview(isin, include_gettex=False, expand_allocations=expand)
    time.sleep(delay)
    return {
        "isin": data.get("isin"),
        "name": data.get("name"),
        "provider": data.get("fund_provider"),
        "index": data.get("index"),
        "investment_focus": data.get("investment_focus"),
        "ter": data.get("ter"),
        "fund_size_eur_m": data.get("fund_size_eur"),
        "replication": data.get("replication"),
        "distribution_policy": data.get("distribution_policy"),
        "distribution_frequency": data.get("distribution_frequency"),
        "fund_currency": data.get("fund_currency"),
        "currency_hedged": data.get("currency_hedged"),
        "fund_domicile": data.get("fund_domicile"),
        "legal_structure": data.get("legal_structure"),
        "strategy_risk": data.get("strategy_risk"),
        "sustainability": data.get("sustainability"),
        "volatility_1y": data.get("volatility_1y"),
        "inception_date": data.get("inception_date"),
        "holdings_date": data.get("holdings_date"),
        "top_holdings": data.get("top_holdings", [])[:5],
        "countries": data.get("countries", [])[:5],
        "sectors": data.get("sectors", [])[:5],
    }


def scrape_overview_row(isin: str, delay: float = 0.3) -> Optional[dict]:
    """
    Use load_overview() for lightweight stats (returns, volatility, etc.)
    without fetching the full ETF profile page.
    """
    try:
        df = load_overview(isin=isin)
        time.sleep(delay)
        if df.empty:
            return None
        row = df.iloc[0]
        return {
            "isin": isin,
            "name": row.get("name"),
            "ter": row.get("ter"),
            "size_m": row.get("size"),
            "currency": row.get("currency"),
            "dividends": row.get("dividends"),
            "replication": row.get("replication"),
            "number_of_holdings": row.get("number_of_holdings"),
            "is_sustainable": row.get("is_sustainable"),
            "yesterday_pct": row.get("yesterday"),
            "last_week_pct": row.get("last_week"),
            "last_month_pct": row.get("last_month"),
            "last_3m_pct": row.get("last_three_months"),
            "last_6m_pct": row.get("last_six_months"),
            "last_1y_pct": row.get("last_year"),
            "last_3y_pct": row.get("last_three_years"),
            "last_5y_pct": row.get("last_five_years"),
            "ytd_2025_pct": row.get("2025"),
            "ytd_2024_pct": row.get("2024"),
            "ytd_2023_pct": row.get("2023"),
            "vol_1y": row.get("last_year_volatility"),
            "vol_3y": row.get("last_three_years_volatility"),
            "max_drawdown_1y": row.get("last_year_max_drawdown"),
            "max_drawdown_5y": row.get("last_five_years_max_drawdown"),
            "return_per_risk_1y": row.get("last_year_return_per_risk"),
            "domicile": row.get("domicile_country"),
            "hedged": row.get("hedged"),
            "inception_date": str(row.get("inception_date", "")),
        }
    except Exception as e:
        return {"isin": isin, "error": str(e)}


def format_table(rows: list[dict]) -> str:
    """Print a compact summary table."""
    headers = ["ISIN", "Name", "TER%", "Size(M€)", "1Y%", "3Y%", "Vol1Y", "Divid.", "Repl."]
    rows_out = []
    for r in rows:
        if not r:
            rows_out.append(["?", "ERROR: None result", "", "", "", "", "", "", ""])
            continue
        if "error" in r:
            rows_out.append([r["isin"], f"ERROR: {r['error']}", "", "", "", "", "", "", ""])
            continue
        rows_out.append([
            r.get("isin", ""),
            (r.get("name") or "")[:40],
            str(r.get("ter", "")),
            str(r.get("size_m", "") or r.get("fund_size_eur_m", "")),
            str(r.get("last_1y_pct", "")),
            str(r.get("last_3y_pct", "")),
            str(r.get("vol_1y", "")),
            str(r.get("dividends", "") or r.get("distribution_policy", "")),
            str(r.get("replication", ""))[:20],
        ])

    col_widths = [max(len(h), max((len(str(r[i])) for r in rows_out), default=0))
                  for i, h in enumerate(headers)]

    def fmt_row(row):
        return " | ".join(str(v).ljust(w) for v, w in zip(row, col_widths))

    sep = "-+-".join("-" * w for w in col_widths)
    lines = [fmt_row(headers), sep] + [fmt_row(r) for r in rows_out]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Scrape ETF data from justETF")
    parser.add_argument("isins", nargs="*", help="One or more ISINs")
    parser.add_argument("--file", help="Text file with ISINs (one per line)")
    parser.add_argument("--output", help="Output file path (CSV or JSON)")
    parser.add_argument("--format", choices=["json", "csv", "table"], default="table")
    parser.add_argument("--expand", action="store_true", help="Expand country/sector breakdowns")
    parser.add_argument("--profile", action="store_true", help="Use full profile scrape (slower, more detail)")
    parser.add_argument("--delay", type=float, default=0.3, help="Delay between requests in seconds")
    args = parser.parse_args()

    isins = list(args.isins)
    if args.file:
        with open(args.file) as f:
            isins += [line.strip() for line in f if line.strip()]

    if not isins:
        parser.print_help()
        sys.exit(1)

    isins = list(dict.fromkeys(isins))  # deduplicate, preserve order
    print(f"Scraping {len(isins)} ETFs...", file=sys.stderr)

    results = []
    for i, isin in enumerate(isins, 1):
        print(f"  [{i}/{len(isins)}] {isin}...", file=sys.stderr, end=" ")
        try:
            if args.profile:
                row = scrape_isin(isin, expand=args.expand, delay=args.delay)
            else:
                row = scrape_overview_row(isin, delay=args.delay)
            results.append(row)
            name = row.get("name", "")[:45] if row else "?"
            print(f"✓ {name}", file=sys.stderr)
        except Exception as e:
            results.append({"isin": isin, "error": str(e)})
            print(f"✗ {e}", file=sys.stderr)

    # Output
    if args.format == "json" or (args.output and args.output.endswith(".json")):
        output = json.dumps(results, indent=2, default=str)
    elif args.format == "csv" or (args.output and args.output.endswith(".csv")):
        if results:
            buf = io.StringIO()
            keys = list(results[0].keys())
            writer = csv.DictWriter(buf, fieldnames=keys, extrasaction="ignore")
            writer.writeheader()
            for r in results:
                if r is None:
                    r = {"isin": "?", "error": "no data returned"}
                writer.writerow({k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in r.items()})
            output = buf.getvalue()
        else:
            output = ""
    else:  # table
        output = format_table(results)

    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"\nSaved to {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
