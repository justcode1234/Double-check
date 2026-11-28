import hashlib
import json
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
EXCLUDE_PARTS = {"private", ".venv", ".git", ".pytest_cache", "__pycache__", "node_modules", "dist", ".qoder-office-pptx-locks"}
EXCLUDE_NAMES = {"account.json", "token.json", "credentials.json"}


def excluded(rel, allow_lightweight=False):
    parts = Path(rel).parts
    if any(part in EXCLUDE_PARTS for part in parts):
        return True
    name = parts[-1]
    if name in EXCLUDE_NAMES or name.endswith(".qoder.site"):
        return True
    if name.startswith("Moo-Moo-Submission-Final-Package"):
        return True
    if name.startswith("Moo-Moo-Runnable-Package") and not allow_lightweight:
        return True
    return False


def walk(includes, allow_lightweight=False):
    files = []
    for inc in includes:
        path = ROOT / inc
        if path.is_file():
            if not excluded(inc, allow_lightweight):
                files.append(inc)
        elif path.is_dir():
            for file in sorted(path.rglob("*")):
                if file.is_file():
                    rel = str(file.relative_to(ROOT))
                    if not excluded(rel, allow_lightweight):
                        files.append(rel)
    return sorted(set(files))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(manifest_path, zip_name, extra_updates=None, allow_lightweight=False):
    manifest = json.loads(manifest_path.read_text())
    files = walk(manifest["includes"], allow_lightweight)
    entries = [{"path": rel, "bytes": (ROOT / rel).stat().st_size, "sha256": sha(ROOT / rel)} for rel in files]
    manifest["files"] = entries
    manifest["payload_file_count"] = len(entries)
    manifest["total_zip_file_count"] = len(entries) + 1
    manifest["manifest_included"] = True
    manifest["generated_at"] = datetime.now(timezone.utc).isoformat()
    manifest["source_head"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    manifest["package"] = zip_name
    results = json.loads((OUT / "submission_assets/submission_results.json").read_text())
    manifest["test_summary"] = results["test_summary"]
    if extra_updates:
        manifest.update(extra_updates)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    archive = OUT / zip_name
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as handle:
        for rel in files:
            handle.write(ROOT / rel, rel)
        handle.write(manifest_path, manifest_path.name)
    (OUT / zip_name.replace(".zip", ".sha256")).write_text(f"{sha(archive)}  {zip_name}\n")
    with zipfile.ZipFile(archive) as handle:
        names = handle.namelist()
        assert manifest_path.name in names
        assert not any(excluded(name, allow_lightweight) and name != manifest_path.name for name in names)
    return len(files), archive.stat().st_size


def main():
    subprocess.run([sys.executable, str(OUT / "refresh_html.py")], check=True)
    light_manifest = OUT / "Moo-Moo-Runnable-Package-Manifest.json"
    light_count, light_bytes = build(light_manifest, "Moo-Moo-Runnable-Package.zip")
    full_manifest_path = OUT / "Moo-Moo-Submission-Final-Package-Manifest.json"
    full = json.loads(full_manifest_path.read_text())
    for required in ("HISTORY.md", "two-vote-signal-check"):
        if required not in full["includes"]:
            full["includes"].insert(full["includes"].index("start.py"), required)
    full["draft"] = False
    full["working_tree_entries"] = len(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).splitlines())
    summary = json.loads((OUT / "submission_assets/submission_results.json").read_text())["test_summary"]
    skill_zip = ROOT / "two-vote-signal-check" / "two-vote-signal-check-cloud.zip"
    skill_note = f"The read-only two-vote-signal-check skill is included with a runner-parity test and a {skill_zip.stat().st_size:,}-byte Cloud ZIP (SHA-256 {sha(skill_zip)})."
    full["notes"] = [
        "Final post-trading submission package; includes the verified source, tests, report, deck, redacted evidence, cached research and reusable skill.",
        "The 27 November final close is reconciled; the book is flat, final NAV is $100,393.24 and the buying loop is stopped.",
        "No account IDs, OAuth tokens, private account files, private competition state, private user paths or Qoder Site descriptors are included.",
        "The zip checksum is stored in the adjacent .sha256 file to avoid a circular manifest hash.",
        "Public hosting of the presentation link is verified with direct deck, PDF and lightweight runnable-package downloads.",
        f"The lightweight public package reproduces the local suite exactly: {summary['passed']} passed, {summary['skipped']} skipped, {summary['failed']} failures, {summary['subtests_passed']} subtests passed.",
        skill_note,
        "Latest independent Windows follow-up is included; numeric self-scores are omitted from judge-facing text.",
        "The source repository is public at https://github.com/justcode1234/Double-check and is supplementary to the self-contained public package.",
        "Dashboard proof captured at 15:21 UTC on 27 Nov 2026 shows NAV $100,213.59; the final post-close broker snapshot is $100,393.24 and fully flat.",
    ]
    full_count, full_bytes = build(full_manifest_path, "Moo-Moo-Submission-Final-Package.zip", extra_updates={
        "draft": False,
        "working_tree_entries": full["working_tree_entries"],
        "notes": full["notes"],
        "html_report_qa": json.loads((OUT / "submission_assets/html_report_qa.json").read_text()),
        "claim_matrix": json.loads((OUT / "submission_assets/claim_evidence_matrix.json").read_text()),
        "submission_form": json.loads((OUT / "submission_assets/submission_form_manifest.json").read_text()),
    }, allow_lightweight=True)
    subprocess.run([sys.executable, str(OUT / "refresh_html.py")], check=True)
    with zipfile.ZipFile(OUT / "Moo-Moo-Runnable-Package.zip") as handle:
        for name in ("moomoo-dual-strategy/reports/competition/Moo-Moo-Submission-Report.html",
                     "moomoo-dual-strategy/reports/competition/Moo-Moo-Submission-Report-Hosted.html"):
            print(name.split("/")[-1], "zip==disk:", handle.read(name) == (OUT / Path(name).name).read_bytes())
    print(json.dumps({"lightweight_files": light_count, "lightweight_bytes": light_bytes,
                      "full_files": full_count, "full_bytes": full_bytes}))


if __name__ == "__main__":
    main()
