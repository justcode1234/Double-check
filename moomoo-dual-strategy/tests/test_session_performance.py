import csv
import importlib.util
import json
import sys
from pathlib import Path

import pytest


@pytest.fixture
def performance_module():
    path = Path(__file__).resolve().parents[1] / "reports/competition/refresh_session_performance.py"
    spec = importlib.util.spec_from_file_location("refresh_session_performance", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_final_broker_nav_completes_fifth_session(performance_module, tmp_path, monkeypatch):
    rows = [
        ("2026-11-20T15:00:00+00:00", 99966.675, 100000.0, -0.033325),
        ("2026-11-23T15:00:00+00:00", 100105.428, 100105.428, 0.0),
        ("2026-11-24T14:00:00+00:00", 98420.0, 100000.0, -1.5753973262696008),
        ("2026-11-24T15:00:00+00:00", 100005.704, 100105.428, -0.09961897370840411),
        ("2026-11-25T15:00:00+00:00", 99949.85, 100105.428, -0.15541414996996794),
        ("2026-11-27T15:51:17+00:00", 100388.05, 100463.9706, -0.07556997752188321),
        ("2026-11-27T18:00:00+00:00", 100393.238, 100463.9706, -0.07040593715096355),
    ]
    equity = tmp_path / "submission_equity.csv"
    with equity.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["at", "nav", "high_water", "drawdown_pct"])
        writer.writerows(rows)
    (tmp_path / "submission_results.json").write_text(json.dumps({
        "account": {"initial_nav": 100000.0, "nav": 100393.238, "drawdown_pct": -0.0704}
    }))
    (tmp_path / "dashboard.json").write_text("{}")
    (tmp_path / "positions.json").write_text("{}")
    audit = tmp_path / "audit"
    audit.mkdir()
    output = tmp_path / "session_performance.json"
    monkeypatch.setattr(sys, "argv", [
        "refresh_session_performance.py",
        "--equity", str(equity),
        "--audit-root", str(audit),
        "--dashboard", str(tmp_path / "dashboard.json"),
        "--positions", str(tmp_path / "positions.json"),
        "--output", str(output),
    ])

    performance_module.main()

    result = json.loads(output.read_text())
    assert result["completed_sessions"] == 5
    assert result["sessions"][-1]["last_runner_nav"] == 100393.238
    assert result["sessions"][-1]["session_return_pct"] == pytest.approx(0.44361047065102355)
    assert result["annualized_sharpe_session_returns"] == pytest.approx(5.599669175188881)
    assert result["total_return_pct"] == pytest.approx(0.393238)
    assert result["return_over_max_observed_drawdown"] == pytest.approx(0.24961195086648266)
    assert result["last_runner_mark"] == 100388.05
    assert result["broker_minus_last_runner_mark"] == 5.19
    assert result["final_session"] == "2026-11-27 half-day reconciled"
