"""
Bulk ISIN lookup script for justETF scraper skill.

Usage:
    python3 bulk_lookup.py --isins LU1681040223 IE00BKM4GZ66 ... [--gettex] [--allocations] [--out out.csv]

Returns a table of ETF data for the given ISINs.
"""
import argparse
import json
import sys
import time

try:
    from justetf_scraping import get_etf_overview
except ImportError:
    print("ERROR: justetf_scraping not installed. Run:")
    print("  pip install git+https://github.com/patjlm/justetf-scraping.git@fix/etf-profile-bugs --break-system-packages")
    sys.exit(1)


def lookup_isins(isins, include_gettex=False, expand_allocations=False, sleep=0.3):
    results = []
    for isin in isins:
        try:
            d = get_etf_overview(isin, include_gettex=include_gettex, expand_allocations=expand_allocations)
            # Flag empty/non-UCITS results
            if d["name"] in (None, "ETF Screener"):
                d["_warning"] = "Not found on justETF (possibly non-UCITS or US-domiciled)"
            results.append({"status": "ok", **d})
        except Exception as e:
            results.append({"status": "error", "isin": isin, "error": str(e)})
        time.sleep(sleep)
    return results


def to_csv(results, filepath):
    import csv
    flat_fields = [
        "isin", "name", "fund_provider", "investment_focus", "index",
        "ter", "fund_size_eur", "replication", "distribution_policy",
        "fund_currency", "fund_domicile", "inception_date", "volatility_1y",
        "sustainability", "_warning", "status", "error"
    ]
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=flat_fields, extrasaction="ignore")
        writer.writeheader()
        for r in results:
            writer.writerow({k: r.get(k, "") for k in flat_fields})
    print(f"Saved to {filepath}")


def print_table(results):
    """Print a compact markdown-style table."""
    headers = ["ISIN", "Name", "TER%", "Size(M)", "Dist.", "Replication"]
    rows = []
    for r in results:
        if r.get("status") == "error":
            rows.append([r["isin"], f"ERROR: {r['error']}", "", "", "", ""])
        elif r.get("_warning"):
            rows.append([r["isin"], r.get("name","?") + " ⚠", "", "", "", ""])
        else:
            rows.append([
                r.get("isin",""),
                (r.get("name") or "")[:50],
                str(r.get("ter") or ""),
                str(r.get("fund_size_eur") or ""),
                r.get("distribution_policy","") or "",
                (r.get("replication") or "")[:25],
            ])
    col_widths = [max(len(str(row[i])) for row in [headers]+rows) for i in range(len(headers))]
    fmt = "  ".join(f"{{:<{w}}}" for w in col_widths)
    print(fmt.format(*headers))
    print("  ".join("-"*w for w in col_widths))
    for row in rows:
        print(fmt.format(*row))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bulk justETF ISIN lookup")
    parser.add_argument("--isins", nargs="+", required=True, help="One or more ISINs")
    parser.add_argument("--gettex", action="store_true", help="Include live gettex quote (slower)")
    parser.add_argument("--allocations", action="store_true", help="Expand country/sector allocations")
    parser.add_argument("--out", help="Output CSV path (optional)")
    parser.add_argument("--json", action="store_true", help="Print raw JSON output")
    args = parser.parse_args()

    results = lookup_isins(
        args.isins,
        include_gettex=args.gettex,
        expand_allocations=args.allocations,
    )

    if args.json:
        print(json.dumps(results, default=str, indent=2))
    else:
        print_table(results)

    if args.out:
        to_csv(results, args.out)
