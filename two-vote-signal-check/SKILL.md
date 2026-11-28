---
name: two-vote-signal-check
description: Use when checking completed five-minute SPY/QQQ bars against the Two-vote runner, reproducing live votes, or validating entry/exit signals without placing orders.
---

# Two-vote signal check

## Overview

Compute the exact Two-vote state from completed bars by calling the repository's own `vote_rules.py` and `vote_live.py`. Use this for cached CSVs or Moomoo Market Data exports. The skill is read-only and fails closed.

## Safety contract

- Never place, modify or cancel an order.
- Never call account, funds, positions, orders, crypto or trading tools.
- Never read credentials, private state or account files.
- Do not reimplement the indicators or session windows. If repository code is unavailable, stop and report the missing dependency.

## Run

From the repository root:

```bash
python3 two-vote-signal-check/scripts/vote_check.py \
  --input two-vote-signal-check/examples/input.csv \
  --date 2026-11-27 \
  --slot 12
```

From an extracted Cloud skill package, run the same command inside `two-vote-signal-check/`; the package carries the required repository source under `repo/`.

Arguments:

- `--input`: CSV with `symbol,end,open,high,low,close,volume,turnover`.
- `--date`: ET session date in `YYYY-MM-DD`.
- `--slot`: optional completed five-minute slot; defaults to the last bar.
- `--output`: optional JSON output path; otherwise JSON is printed to stdout.

## Interpret

For each ticker, report:

- `buy` and `sell`: counts of active long and short rules.
- `rules`: exact `+1`/`-1`/`0` votes.
- `active_long` and `active_short`: why each side has votes.
- `entry_window`: whether a new entry is permitted at this slot.
- `signal`: `+1`, `-1` or `0`.
- `decision`: separate entry and exit booleans with a count-based reason.

A `+1` signal can open a long or exit a short; `-1` can open a short or exit a long. Entries require `entry_window: true`. Exits do not.

## Verify

Run the repository parity test after any change:

```bash
cd moomoo-dual-strategy
.venv/bin/python -m pytest -q tests/test_two_vote_signal_check.py
```

The fixture's expected JSON is generated from the runner. Do not hand-edit expected votes to make a test pass.

## References

- [Ten rules, windows and CSV contract](references/rules.md)
- [Fixture input](examples/input.csv)
- [Runner-derived expected output](examples/expected.json)
