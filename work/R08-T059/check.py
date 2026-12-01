#!/usr/bin/env python3
from __future__ import annotations
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "phone-number"
RUNNER = REPO_ROOT / "tools" / "course_checks" / "r08-t059.py"
WORK_DIR = Path(__file__).resolve().parent


def hash_learner_files() -> dict[str, str]:
    hashes = {}
    for rel in ("phone-number.sql", "phone-number_test.sql", "create_test_table.sql"):
        p = EXERCISE_DIR / rel
        hashes[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return hashes


def main() -> int:
    before = hash_learner_files()
    runs = []

    # 1. Real reference
    p_real = subprocess.run([sys.executable, str(RUNNER)], text=True, capture_output=True)
    if p_real.returncode != 0:
        raise AssertionError(f"Real reference failed: {p_real.stderr}")
    runs.append({"case": "real_reference", "returncode": p_real.returncode, "stdout": p_real.stdout.strip()})

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        # 2. Failing reference
        bad_ex = tmp / "bad_example.sql"
        bad_ex.write_text("UPDATE \"phone-number\" SET result = '0000000000';\n")
        p_fail = subprocess.run([sys.executable, str(RUNNER), "--example", str(bad_ex)], text=True, capture_output=True)
        if p_fail.returncode == 0:
            raise AssertionError("Failing reference unexpectedly passed")
        runs.append({"case": "failing_reference", "returncode": p_fail.returncode, "stderr": p_fail.stderr.strip()})

        # 3. Empty test selection
        empty_test = tmp / "empty_test.sql"
        empty_test.write_text(".mode json\n.once output.json\nSELECT '[]';\n")
        p_empty = subprocess.run([sys.executable, str(RUNNER), "--test-sql", str(empty_test)], text=True, capture_output=True)
        if p_empty.returncode == 0:
            raise AssertionError("Empty test selection unexpectedly passed")
        runs.append({"case": "empty_test_selection", "returncode": p_empty.returncode, "stderr": p_empty.stderr.strip()})

    after = hash_learner_files()
    if before != after:
        raise AssertionError("Learner files were modified during check!")

    sqlite_ver = subprocess.check_output(["sqlite3", "--version"], text=True).strip()
    py_ver = sys.version.split()[0]

    summary = {
        "task": "R08-T059",
        "tool_versions": {"sqlite3": sqlite_ver, "python3": py_ver},
        "learner_hashes_unchanged": before == after,
        "runs": runs,
    }
    (WORK_DIR / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"PASS: {p_real.stdout.strip()}, negative_checks=2/2, learner_hashes_unchanged=True")
    return 0


if __name__ == "__main__":
    sys.exit(main())
