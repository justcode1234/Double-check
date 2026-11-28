#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import shutil
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "two-vote-signal-check"
PROJECT = ROOT / "moomoo-dual-strategy"
EXCLUDE_PARTS = {"private", ".venv", ".git", "__pycache__", ".pytest_cache", "node_modules", "dist"}


def build(output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="two-vote-skill-") as temporary:
        staging = Path(temporary) / "two-vote-signal-check"
        (staging / "scripts").mkdir(parents=True)
        (staging / "references").mkdir()
        (staging / "examples").mkdir()
        for relative in ("SKILL.md", "scripts/vote_check.py", "references/rules.md", "examples/input.csv", "examples/expected.json"):
            shutil.copy2(SKILL / relative, staging / relative)
        repo = staging / "repo" / "moomoo-dual-strategy"
        for source in sorted((PROJECT / "src" / "dual_strategy").rglob("*.py")):
            relative = source.relative_to(PROJECT / "src")
            if any(part in EXCLUDE_PARTS for part in relative.parts):
                continue
            destination = repo / "src" / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        for relative in ("config/competition.yaml", "requirements.lock", "pyproject.toml"):
            source = PROJECT / relative
            if source.is_file():
                destination = repo / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
        files = sorted(path for path in staging.rglob("*") if path.is_file())
        for path in files:
            if path.suffix in {".py", ".md", ".yaml", ".yml", ".toml", ".lock", ".csv", ".json"}:
                text = path.read_text(encoding="utf-8", errors="ignore")
                if "/home/" in text or "C:\\Users" in text:
                    raise RuntimeError(f"Private path found in {path.relative_to(staging)}")
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as handle:
            for path in files:
                handle.write(path, path.relative_to(Path(temporary)))
    return {
        "path": str(output),
        "bytes": output.stat().st_size,
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "files": len(files),
    }


def main():
    parser = argparse.ArgumentParser(description="Package the self-contained Cloud skill ZIP")
    parser.add_argument("--output", type=Path, default=SKILL / "two-vote-signal-check-cloud.zip")
    args = parser.parse_args()
    print(build(args.output))


if __name__ == "__main__":
    main()
