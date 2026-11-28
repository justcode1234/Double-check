# Two-vote rules and input contract

## Signal

Each completed five-minute bar produces one vote per rule: `+1` long, `-1` short, `0` flat. A side is supported only when at least `required_votes` rules agree and fewer than `required_votes` oppose it. The competition config sets `required_votes: 2`.

`+1` can open a long or exit a short. `-1` can open a short or exit a long. `entry_window` is false after the last permitted entry slot; exits remain valid.

## Ten rules

| Rule | Short entry | Short exit | Long side |
|---|---|---|---|
| Donchian | Close crosses below prior 20-bar low | Close above prior 10-bar high | Mirror |
| Keltner | Close crosses below EMA20 − 2 × ATR10 | Close above EMA20 | Mirror |
| RSI(2) | RSI(2) > 90 while close < SMA200 | Close < SMA5 | Mirror |
| MACD (12, 26, 9) | MACD crosses below signal while MACD < 0 | MACD crosses above signal | Mirror |
| DMI/ADX (14) | −DI crosses above +DI with ADX ≥ 25 | +DI above −DI | Mirror |
| Stochastic (14, 3) | %K crosses below %D from ≥ 80 | %K ≤ 20 | Mirror |
| Chandelier (22, 3) | Close crosses below prior 22-bar high − 3 × ATR22 | Close above prior 22-bar low + 3 × ATR22 | Mirror |
| Turtle Soup | False breakout above prior 20-bar high, confirmed by next open | Close at breakout high or 20-bar midrange | Mirror |
| NR7 | After a narrowest-range-of-7 day, close below first 15-minute low | Close at/above first 15-minute high | Mirror |
| Noise-area | SPY only: close below noise band and VWAP at a decision time | Next decision time or close | Above both |

The seven indicator rules, Turtle Soup and NR7 use the runner's first-window-per-direction session logic in `vote_rules.py`. Noise-area uses the runner's `noise_decision` implementation in `intraday.py`; it is never added to QQQ.

## Session windows

- Regular session: 09:30–16:00 ET; entries 10:00–14:30 ET.
- Entry slot: `FIRST_ENTRY = 6`; last entry slot is `min(60, expected_slots − 6)`.
- Half-day 27 Nov 2026: 09:30–13:00 ET; last entry slot 36 (12:30 ET).
- Noise-area decision times: 10:30, 11:30, 13:30, 14:30 ET, filtered by the session close and flatten.
- Provide 20 prior completed sessions plus the target session. The script fails closed on missing sessions, gaps, duplicate bars, invalid values or incomplete Noise-area inputs.

## CSV schema

Required columns:

```text
symbol,end,open,high,low,close,volume,turnover
```

- `symbol`: `SPY`/`US.SPY` or `QQQ`/`US.QQQ`.
- `end`: bar-end timestamp in ET, ISO 8601 or epoch milliseconds.
- Prices and turnover must be finite; OHLC must be positive; volume must be non-negative.
- One row per completed five-minute bar. Sort order does not matter.

## Output

The script returns the runner's exact `buy`, `sell`, `rules`, `entry_window` and `signal` fields for each ticker, plus:

- `active_long` / `active_short`: names of rules currently voting on that side.
- `decision.entry_long` / `entry_short`: true only inside the entry window.
- `decision.exit_long` / `exit_short`: opposite-side signal, independent of entry window.
- `decision.reason`: count-based explanation.
- `safety.read_only: true` and empty `order_tools`.

The skill never places, modifies or cancels orders and never reads account, funds, positions or order data.
