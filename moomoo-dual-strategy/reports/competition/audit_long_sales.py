#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
SOURCE = PROJECT / "src"
if str(SOURCE) not in sys.path:
    sys.path.insert(0, str(SOURCE))

from dual_strategy.competition.planner import long_sale_net


def audit(trade_log, since):
    sales = []
    with Path(trade_log).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["session"] < since or row["sleeve"] != "two_vote":
                continue
            if row["action"] != "sell" or row["side"] != "SELL" or row["status"] != "FILLED":
                continue
            shares = int(row["shares"])
            sale_price = float(row["avg_price"])
            gross = float(row["realized_gross"])
            implied_entry = sale_price - gross / shares
            net = long_sale_net(implied_entry, shares, sale_price)
            sales.append({
                "session": row["session"],
                "symbol": row["symbol"],
                "shares": shares,
                "sale_price": sale_price,
                "realized_gross": gross,
                "implied_entry_price": round(implied_entry, 6),
                "net_after_fees": round(net, 3),
                "profitable": net > 0,
                "reason": row["reason"],
                "broker_order_id": row["broker_order_id"],
            })
    return {
        "since": since,
        "sale_count": len(sales),
        "all_profitable": bool(sales) and all(row["profitable"] for row in sales),
        "sales": sales,
        "method": "Implied entry price = sale price - realized gross / shares; net subtracts entry order fee, sale order fee and activity fee using planner.long_sale_net.",
    }


def main():
    parser = argparse.ArgumentParser(description="Audit long sales against the profit-only rule")
    parser.add_argument("--trade-log", type=Path, default=Path(__file__).parent / "submission_assets" / "submission_trade_log.csv")
    parser.add_argument("--since", default="2026-11-25")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit(args.trade_log, args.since)
    text = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0 if result["all_profitable"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
