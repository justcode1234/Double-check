import csv
import importlib.util
import json
from datetime import date, datetime
from pathlib import Path

import pytest

from dual_strategy.competition import intraday as I
from dual_strategy.competition.signals import Bar5
from dual_strategy.competition.vote_live import CFG, indicator_votes
from dual_strategy.competition.vote_rules import last_entry, supported_side
from dual_strategy.data.calendar import NY, session_bounds

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "two-vote-signal-check"
FIXTURE = SKILL / "examples" / "input.csv"
EXPECTED = SKILL / "examples" / "expected.json"


def load_vote_check():
    path = SKILL / "scripts" / "vote_check.py"
    spec = importlib.util.spec_from_file_location("two_vote_signal_check", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def runner_reference():
    days = {}
    with FIXTURE.open(newline="") as handle:
        for row in csv.DictReader(handle):
            end = datetime.fromisoformat(row["end"]).astimezone(NY)
            bar = Bar5(end, *[float(row[name]) for name in ("open", "high", "low", "close", "volume", "turnover")])
            days.setdefault(row["symbol"], {}).setdefault(end.date(), []).append(bar)
    slot = 12
    tickers = {}
    for symbol, sessions in days.items():
        ordered = sorted(sessions)
        history = [sessions[day] for day in ordered[:-1]]
        today = sessions[ordered[-1]][:slot]
        opened, closed = session_bounds(date(2026, 11, 27))
        n = I.expected_slots(opened, closed)
        votes = indicator_votes(history, today, n, slot)
        if symbol == "US.SPY":
            target = 0
            for tick in I.noise_decision_times(opened, closed, CFG["noise"]["decision_times"]):
                if tick > today[-1].end:
                    break
                decision = I.noise_decision(today, {day: sessions[day] for day in ordered[:-1]}, history[-1][-1].close, tick, opened, CFG["noise"])
                assert decision["target"] is not None
                target = decision["target"]
            votes["Noise-area"] = target if slot < n - 1 else 0
        buy = sum(value > 0 for value in votes.values())
        sell = sum(value < 0 for value in votes.values())
        tickers[symbol] = {
            "buy": buy,
            "sell": sell,
            "rules": votes,
            "entry_window": slot <= last_entry(n),
            "signal": supported_side(sell, buy, CFG["two_vote"]["required_votes"]),
        }
    return tickers


def test_vote_check_matches_runner_on_cached_fixture():
    vote_check = load_vote_check()

    result = vote_check.compute(FIXTURE, "2026-11-27", 12)

    reference = runner_reference()
    fixture_expected = json.loads(EXPECTED.read_text())["tickers"]
    for symbol, expected in reference.items():
        actual = result["tickers"][symbol]
        assert {key: actual[key] for key in expected} == expected
        assert {key: actual[key] for key in fixture_expected[symbol]} == fixture_expected[symbol]
        assert actual["active_long"] == [name for name, value in expected["rules"].items() if value > 0]
        assert actual["active_short"] == [name for name, value in expected["rules"].items() if value < 0]
        assert actual["decision"]["entry_long"] == (expected["signal"] == 1 and expected["entry_window"])
        assert actual["decision"]["entry_short"] == (expected["signal"] == -1 and expected["entry_window"])
        assert actual["decision"]["exit_long"] == (expected["signal"] == -1)
        assert actual["decision"]["exit_short"] == (expected["signal"] == 1)
    assert result["tickers"]["US.SPY"]["signal"] == 1
    assert result["tickers"]["US.QQQ"]["signal"] == 0
