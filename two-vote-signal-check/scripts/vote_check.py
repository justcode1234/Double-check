#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path


def _source_path():
    here = Path(__file__).resolve()
    candidates = (
        here.parents[2] / "moomoo-dual-strategy" / "src",
        here.parents[1] / "repo" / "moomoo-dual-strategy" / "src",
    )
    for candidate in candidates:
        if (candidate / "dual_strategy" / "competition" / "vote_rules.py").is_file():
            return candidate
    raise RuntimeError("Repository vote code not found; package the skill with repo/moomoo-dual-strategy/src")


SOURCE = _source_path()
if str(SOURCE) not in sys.path:
    sys.path.insert(0, str(SOURCE))

from dual_strategy.competition import intraday as I
from dual_strategy.competition.signals import Bar5
from dual_strategy.competition.vote_live import CFG, MarketDataError, indicator_votes, regular_bars
from dual_strategy.competition.vote_rules import SYMBOLS, last_entry, supported_side
from dual_strategy.data.calendar import NY, session_bounds

REQUIRED_COLUMNS = ("symbol", "end", "open", "high", "low", "close", "volume", "turnover")


def _parse_end(value):
    text = value.strip()
    try:
        if text.replace(".", "", 1).isdigit():
            stamp = float(text)
            if stamp > 10_000_000_000:
                stamp /= 1000
            return datetime.fromtimestamp(stamp, NY)
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Invalid bar end: {value!r}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=NY)
    return parsed.astimezone(NY)


def _normalize_symbol(value):
    symbol = value.strip().upper()
    if not symbol.startswith("US."):
        symbol = f"US.{symbol}"
    if symbol not in SYMBOLS:
        raise ValueError(f"Unsupported symbol: {value!r}; expected SPY or QQQ")
    return symbol


def _load_bars(path):
    grouped = defaultdict(lambda: defaultdict(list))
    seen = set()
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in REQUIRED_COLUMNS if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"Missing CSV columns: {', '.join(missing)}")
        for line, row in enumerate(reader, start=2):
            try:
                symbol = _normalize_symbol(row["symbol"])
                end = _parse_end(row["end"])
                values = [float(row[name]) for name in ("open", "high", "low", "close", "volume", "turnover")]
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid CSV row {line}: {exc}") from exc
            if not all(math.isfinite(value) for value in values):
                raise ValueError(f"Invalid CSV row {line}: non-finite value")
            key = (symbol, end)
            if key in seen:
                raise ValueError(f"Duplicate bar: {symbol} {end.isoformat()}")
            seen.add(key)
            grouped[symbol][end.date()].append(Bar5(end, *values))
    for symbol, sessions in grouped.items():
        for day, bars in sessions.items():
            bars.sort(key=lambda bar: bar.end)
            opened, closed = session_bounds(day)
            if opened is None:
                raise ValueError(f"No trading session for {symbol} {day.isoformat()}")
            regular_bars(bars, opened, closed)
    return grouped


def _decision(signal, entry_window):
    return {
        "entry_long": bool(signal == 1 and entry_window),
        "entry_short": bool(signal == -1 and entry_window),
        "exit_long": bool(signal == -1),
        "exit_short": bool(signal == 1),
        "reason": (
            "2+ long votes and fewer than 2 short votes"
            if signal == 1
            else "2+ short votes and fewer than 2 long votes"
            if signal == -1
            else "no side has 2+ votes with fewer than 2 oppositions"
        ),
    }


def compute(input_path, session, slot=None):
    grouped = _load_bars(input_path)
    target = date.fromisoformat(str(session))
    required = int(CFG["two_vote"]["required_votes"])
    output = {
        "schema_version": 1,
        "source": str(input_path),
        "session": target.isoformat(),
        "slot": slot,
        "required_votes": required,
        "tickers": {},
        "safety": {"read_only": True, "order_tools": []},
    }
    for symbol in SYMBOLS:
        sessions = grouped.get(symbol)
        if not sessions:
            raise ValueError(f"No bars for {symbol}")
        ordered = sorted(sessions)
        if target not in sessions:
            raise ValueError(f"No {target.isoformat()} session for {symbol}")
        prior_days = [day for day in ordered if day < target][-20:]
        if len(prior_days) < 20:
            raise ValueError(f"{symbol} requires 20 prior sessions; found {len(prior_days)}")
        target_bars = sessions[target]
        chosen_slot = len(target_bars) if slot is None else int(slot)
        if not 1 <= chosen_slot <= len(target_bars):
            raise ValueError(f"{symbol} slot must be 1..{len(target_bars)}; got {chosen_slot}")
        opened, closed = session_bounds(target)
        n = I.expected_slots(opened, closed)
        history = [sessions[day] for day in prior_days]
        today = regular_bars(target_bars[:chosen_slot], opened, target_bars[chosen_slot - 1].end)
        votes = indicator_votes(history, today, n, chosen_slot)
        if symbol == "US.SPY":
            prior = {day: sessions[day] for day in prior_days}
            target_vote = 0
            for tick in I.noise_decision_times(opened, closed, CFG["noise"]["decision_times"]):
                if tick > today[-1].end:
                    break
                decision = I.noise_decision(today, prior, history[-1][-1].close, tick, opened, CFG["noise"])
                if decision["target"] is None:
                    raise MarketDataError(f"Incomplete SPY Noise-area inputs at {tick.isoformat()}")
                target_vote = int(decision["target"])
            votes["Noise-area"] = target_vote if chosen_slot < n - 1 else 0
        buy = sum(value > 0 for value in votes.values())
        sell = sum(value < 0 for value in votes.values())
        entry_window = chosen_slot <= last_entry(n)
        signal = supported_side(sell, buy, required)
        output["tickers"][symbol] = {
            "buy": buy,
            "sell": sell,
            "rules": votes,
            "active_long": [name for name, value in votes.items() if value > 0],
            "active_short": [name for name, value in votes.items() if value < 0],
            "entry_window": entry_window,
            "signal": signal,
            "decision": _decision(signal, entry_window),
        }
    output["slot"] = chosen_slot
    output["bar_end"] = grouped[SYMBOLS[0]][target][chosen_slot - 1].end.isoformat()
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only Two-vote signal check using repository vote code")
    parser.add_argument("--input", required=True, help="CSV with symbol,end,open,high,low,close,volume,turnover")
    parser.add_argument("--date", required=True, help="ET session date, YYYY-MM-DD")
    parser.add_argument("--slot", type=int, help="Completed five-minute slot; default is the last bar")
    parser.add_argument("--output", type=Path, help="Write JSON to this path instead of stdout")
    args = parser.parse_args(argv)
    try:
        result = compute(args.input, args.date, args.slot)
    except (OSError, ValueError, KeyError, RuntimeError, MarketDataError) as exc:
        print(json.dumps({"error": str(exc), "read_only": True}, indent=2))
        return 2
    text = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
