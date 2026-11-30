#!/usr/bin/env python3
"""Evidence check for R08-T039: tests tools/course_checks/r08-t039.py.

Runs the isolated collatz-conjecture runner in several scenarios and asserts
the exit status of each one. Around every run it hashes every file in the
exercise directory and checks that the temporary area is empty afterwards.

Usage:  python3 work/R08-T039/check.py
Exit:   0 if every assertion holds, 1 otherwise.
Writes: work/R08-T039/results.json and work/R08-T039/versions.txt
"""

from __future__ import annotations

import hashlib
import json
import platform
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RUNNER = REPO / "tools" / "course_checks" / "r08-t039.py"
EXERCISE = REPO / "exercises" / "practice" / "collatz-conjecture"
INPUTS = HERE / "inputs"

# First, middle and final cases of collatz-conjecture_test.sql.
NAMED_CASES = ["zero steps for one", "even and odd steps", "large number of even and odd steps"]


def tree_hashes() -> dict[str, str]:
    return {
        str(p.relative_to(EXERCISE)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(EXERCISE.rglob("*"))
        if p.is_file()
    }


def run_runner(args: list[str], tmp_root: Path, interrupt_after: float | None = None):
    cmd = [sys.executable, str(RUNNER), "--json", "--tmp-root", str(tmp_root), *args]
    if interrupt_after is None:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        return proc.returncode, proc.stdout, proc.stderr
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(interrupt_after)
    proc.send_signal(signal.SIGINT)  # what Ctrl-C would send
    out, err = proc.communicate(timeout=60)
    return proc.returncode, out, err


SCENARIOS = [
    {
        "name": "reference passes",
        "args": [],
        "expect_exit": 0,
        "expect_named_pass": True,
    },
    {
        "name": "learner stub is still unsolved",
        "args": ["--reference", str(EXERCISE / "collatz-conjecture.sql")],
        "expect_exit": 1,
    },
    {
        "name": "deliberately failing reference (off by one)",
        "args": ["--reference", str(INPUTS / "off_by_one.sql")],
        "expect_exit": 1,
    },
    {
        "name": "empty test selection",
        "args": ["--only"],
        "expect_exit": 2,
    },
    {
        "name": "sqlite3 error (invalid SQL)",
        "args": ["--reference", str(INPUTS / "syntax_error.sql")],
        "expect_exit": 3,
    },
    {
        "name": "child timeout (endless query)",
        "args": ["--reference", str(INPUTS / "endless.sql"), "--timeout", "2"],
        "expect_exit": 3,
    },
    {
        "name": "interrupted with SIGINT (endless query)",
        "args": ["--reference", str(INPUTS / "endless.sql")],
        "interrupt_after": 2.0,
        "expect_nonzero": True,
    },
]


def main() -> int:
    results = []
    all_ok = True
    with tempfile.TemporaryDirectory(prefix="r08-t039-check-") as tmp:
        tmp_root = Path(tmp)
        for sc in SCENARIOS:
            before = tree_hashes()
            code, out, err = run_runner(sc["args"], tmp_root, sc.get("interrupt_after"))
            after = tree_hashes()
            leftovers = [p.name for p in tmp_root.iterdir()]

            checks = {}
            if "expect_exit" in sc:
                checks["exit status"] = code == sc["expect_exit"]
            if sc.get("expect_nonzero"):
                checks["exit status non-zero"] = code != 0
            checks["learner files unchanged"] = before == after
            checks["temp files cleaned up"] = not leftovers
            summary = None
            try:
                summary = json.loads(out)
            except json.JSONDecodeError:
                pass
            if sc.get("expect_named_pass"):
                passed = {c["name"] for c in (summary or {}).get("cases", []) if c["status"] == "pass"}
                checks["named cases pass"] = all(n in passed for n in NAMED_CASES)
                checks["case count > 0"] = bool(summary) and summary["executed"] > 0

            ok = all(checks.values())
            all_ok &= ok
            print(f"{'PASS' if ok else 'FAIL'}  {sc['name']}  (exit {code})")
            for label, good in checks.items():
                if not good:
                    print(f"        x {label}")
            results.append(
                {
                    "scenario": sc["name"],
                    "args": [a.replace(str(REPO) + "/", "") for a in sc["args"]],
                    "expected_exit": sc.get("expect_exit", "non-zero"),
                    "actual_exit": code,
                    "checks": checks,
                    "runner_summary": summary,
                    "stderr": err.strip()[-500:],
                    "ok": ok,
                }
            )

    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    sqlite_version = subprocess.run(["sqlite3", "--version"], capture_output=True, text=True).stdout
    (HERE / "versions.txt").write_text(
        f"python {platform.python_version()}\n"
        f"sqlite3 {sqlite_version.strip()}\n"
        f"platform {platform.platform()}\n"
    )
    print("all checks passed" if all_ok else "SOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
