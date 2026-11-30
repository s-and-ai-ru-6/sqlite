#!/usr/bin/env python3
"""Evidence check for R08-T043 (kindergarten-garden mutation test).

Usage:  python3 work/R08-T043/check.py
Exit:   0 if every assertion holds, 1 otherwise.
Writes: work/R08-T043/results.json and work/R08-T043/versions.txt

Around every run it hashes every file in the exercise directory and checks
that the runner's temporary area is empty afterwards.
"""

from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RUNNER = REPO / "tools/course_checks/r08-t043.py"
EXERCISE = REPO / "exercises/practice/kindergarten-garden"
MUTANT = HERE / "inputs/fixed_width.sql"
SMALLEST = "1fc316ed-17ab-4fba-88ef-3ae78296b692"  # garden with single student
REJECTING = {
    "garden with single student",
    "different garden with single student",
    "garden with two students",
    "second student's garden",
    "third student's garden",
}


def tree_hashes() -> dict[str, str]:
    return {str(p.relative_to(EXERCISE)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(EXERCISE.rglob("*")) if p.is_file()}


def sql_tokens(path: Path) -> list[str]:
    text = re.sub(r"--[^\n]*", "", path.read_text())  # drop comments
    return re.findall(r"\w+|[^\s\w]", text)


def main() -> int:
    results, all_ok = [], True

    # A formatting-only change is not a valid mutation.
    differs = sql_tokens(MUTANT) != sql_tokens(EXERCISE / ".meta/example.sql")
    print(f"{'PASS' if differs else 'FAIL'}  mutant changes code, not just formatting")
    all_ok &= differs
    results.append({"scenario": "mutant differs in tokens, not only formatting", "ok": differs})

    scenarios = [
        ("reference passes all 17 cases", [], 0),
        ("mutant is rejected by the partial-garden cases", ["--reference", str(MUTANT)], 1),
        ("reference passes the smallest case alone", ["--only", SMALLEST], 0),
        ("mutant fails the smallest case alone", ["--only", SMALLEST, "--reference", str(MUTANT)], 1),
        ("learner stub is still unsolved", ["--reference", str(EXERCISE / "kindergarten-garden.sql")], 1),
        ("empty test selection", ["--only"], 2),
    ]
    with tempfile.TemporaryDirectory(prefix="r08-t043-check-") as tmp:
        tmp_root = Path(tmp)
        for name, extra, expect in scenarios:
            before = tree_hashes()
            proc = subprocess.run([sys.executable, str(RUNNER), "--json", "--tmp-root", str(tmp_root), *extra],
                                  capture_output=True, text=True, timeout=300)
            after = tree_hashes()
            summary = json.loads(proc.stdout) if proc.stdout.strip() else None
            checks = {
                "exit status": proc.returncode == expect,
                "learner files unchanged": before == after,
                "temp files cleaned up": not any(tmp_root.iterdir()),
            }
            if name.startswith("reference passes all"):
                checks["17 cases executed"] = bool(summary) and summary["executed"] == 17
            if name.startswith("mutant is rejected") and summary:
                failed = {f["name"] for f in summary["failed"]}
                checks["exactly the 5 partial-garden cases reject it"] = failed == REJECTING
            if name.startswith("mutant fails the smallest") and summary:
                checks["named assertion fails"] = [f["name"] for f in summary["failed"]] == ["garden with single student"]
            ok = all(checks.values())
            all_ok &= ok
            print(f"{'PASS' if ok else 'FAIL'}  {name}  (exit {proc.returncode}, expected {expect})")
            for label, good in checks.items():
                if not good:
                    print(f"        x {label}")
            results.append({
                "scenario": name,
                "args": [a.replace(str(REPO) + "/", "") for a in extra],
                "expected_exit": expect,
                "actual_exit": proc.returncode,
                "checks": checks,
                "runner_summary": summary,
                "ok": ok,
            })

    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    sqlite_version = subprocess.run(["sqlite3", "--version"], capture_output=True, text=True).stdout.strip()
    (HERE / "versions.txt").write_text(
        f"python {platform.python_version()}\nsqlite3 {sqlite_version}\nplatform {platform.platform()}\n"
    )
    print("all checks passed" if all_ok else "SOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
