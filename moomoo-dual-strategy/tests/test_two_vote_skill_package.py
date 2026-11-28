import importlib.util
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "two-vote-signal-check"
PROJECT_PYTHON = ROOT / "moomoo-dual-strategy" / ".venv" / "bin" / "python"


def load_packager():
    path = SKILL / "scripts" / "package_cloud.py"
    spec = importlib.util.spec_from_file_location("two_vote_skill_packager", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cloud_zip_is_self_contained_and_runs_outside_repo(tmp_path):
    packager = load_packager()
    archive = tmp_path / "two-vote-signal-check-cloud.zip"

    packager.build(archive)

    assert archive.stat().st_size < 50_000_000
    with zipfile.ZipFile(archive) as handle:
        names = handle.namelist()
        assert all(name.startswith("two-vote-signal-check/") for name in names)
        assert "two-vote-signal-check/SKILL.md" in names
        assert "two-vote-signal-check/scripts/vote_check.py" in names
        assert "two-vote-signal-check/references/rules.md" in names
        assert "two-vote-signal-check/examples/input.csv" in names
        assert "two-vote-signal-check/examples/expected.json" in names
        assert "two-vote-signal-check/repo/moomoo-dual-strategy/src/dual_strategy/competition/vote_rules.py" in names
        assert "two-vote-signal-check/repo/moomoo-dual-strategy/src/dual_strategy/competition/vote_live.py" in names
        assert "two-vote-signal-check/repo/moomoo-dual-strategy/config/competition.yaml" in names
        assert sum(info.file_size for info in handle.infolist()) < 50_000_000
        forbidden = [name for name in names if any(part in {"private", ".venv", ".git", "__pycache__", "dist"} for part in Path(name).parts)]
        assert forbidden == []
        handle.extractall(tmp_path / "extracted")

    output = tmp_path / "output.json"
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    subprocess.run(
        [
            str(PROJECT_PYTHON),
            str(tmp_path / "extracted" / "two-vote-signal-check" / "scripts" / "vote_check.py"),
            "--input", str(tmp_path / "extracted" / "two-vote-signal-check" / "examples" / "input.csv"),
            "--date", "2026-11-27",
            "--slot", "12",
            "--output", str(output),
        ],
        check=True,
        env=env,
        capture_output=True,
        text=True,
    )
    result = json.loads(output.read_text())
    expected = json.loads((tmp_path / "extracted" / "two-vote-signal-check" / "examples" / "expected.json").read_text())
    for symbol, want in expected["tickers"].items():
        got = result["tickers"][symbol]
        assert {key: got[key] for key in want} == want
