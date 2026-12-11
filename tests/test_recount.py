"""scripts/recount.py agrees with the committed results, and notices a changed number on either
side: a reported value, or one raw reply."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "recount.py"


def recount(results: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--results", str(results)],
        capture_output=True,
        text=True,
        check=False,
    )


def copy(tmp_path: Path) -> Path:
    return Path(shutil.copytree(ROOT / "results", tmp_path / "results"))


def test_recount_matches_the_committed_results():
    done = recount(ROOT / "results")
    assert done.returncode == 0, done.stdout[-2000:]
    assert done.stdout.rstrip().endswith(", 0 mismatched")


def test_a_changed_reported_value_is_a_mismatch(tmp_path):
    results = copy(tmp_path)
    path = results / "main" / "summary.json"
    summary = json.loads(path.read_text())
    summary["verdicts"]["P1"]["mean"] += 0.01
    path.write_text(json.dumps(summary))
    done = recount(results)
    assert done.returncode == 1
    assert re.search(r"^main: P1 .*MISMATCH$", done.stdout, re.MULTILINE)


def test_a_changed_reply_is_a_mismatch(tmp_path):
    results = copy(tmp_path)
    path = results / "main" / "log.jsonl"
    records = [json.loads(line) for line in path.read_text().splitlines()]
    first = next(r for r in records if r["op"] == "open" and r["copy"] == "sound")
    first["reply"] = "<none/>"
    path.write_text("".join(json.dumps(r) + "\n" for r in records))
    done = recount(results)
    assert done.returncode == 1
    assert re.search(r"^main: open false_flags .*MISMATCH$", done.stdout, re.MULTILINE)
