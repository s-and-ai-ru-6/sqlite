#!/usr/bin/env python3
"""Evidence check for R08-T040 (largest-series-product contract examples).

Usage:  python3 work/R08-T040/check.py
Exit:   0 if every assertion holds, 1 otherwise.
Writes: work/R08-T040/results.json and work/R08-T040/versions.txt

Checks:
- the decision table in .docs/hints.md lists exactly the enabled test inputs
  and outcomes from create_test_table.sql (no more, no fewer, same values);
- the reference passes all 15 cases via tools/course_checks/r08-t040.py;
- a reference with the three error checks in reverse order still passes,
  so the tests (and the hint) impose no rule ordering;
- a mutant without the "span = 0 gives 1" rule fails the two 0-span cases;
- the learner stub is still unsolved; an empty selection exits 2;
- learner files are unchanged and temp files are removed around every run.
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
RUNNER = REPO / "tools/course_checks/r08-t040.py"
EXERCISE = REPO / "exercises/practice/largest-series-product"
HINTS = EXERCISE / ".docs/hints.md"
INPUTS = HERE / "inputs"


def tree_hashes() -> dict[str, str]:
    return {str(p.relative_to(EXERCISE)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(EXERCISE.rglob("*")) if p.is_file()}


def test_cases() -> set[tuple]:
    """(digits, span, expected_result, expected_error) from the generated test table."""
    script = (EXERCISE / "create_test_table.sql").read_text() + \
        "\n.mode json\nSELECT digits, span, expected_result, expected_error FROM tests;\n"
    out = subprocess.run(["sqlite3", "-bail"], input=script, capture_output=True, text=True, check=True).stdout
    return {(r["digits"], r["span"], r["expected_result"], r["expected_error"]) for r in json.loads(out)}


def hint_table(long_digits: str) -> list[tuple]:
    """Rows of the decision table in hints.md, as the same 4-tuples."""
    rows = []
    for line in HINTS.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 4 or not cells[1].endswith("`"):
            continue
        m = re.fullmatch(r"(?:`'(?P<d>[^']*)'`|50-digit number), `(?P<s>-?\d+)`", cells[1])
        if not m:
            continue
        digits = m["d"] if m["d"] is not None else long_digits
        result = None if cells[2] == "`NULL`" else int(cells[2].strip("`"))
        error = None if cells[3] == "`NULL`" else cells[3].strip("`")
        rows.append((digits, int(m["s"]), result, error))
    return rows


def main() -> int:
    results, all_ok = [], True

    def record(name: str, checks: dict, **extra) -> None:
        nonlocal all_ok
        ok = all(checks.values())
        all_ok &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        for label, good in checks.items():
            if not good:
                print(f"        x {label}")
        results.append({"scenario": name, "checks": checks, "ok": ok, **extra})

    cases = test_cases()
    long_digits = next(d for d, *_ in cases if len(d) == 50)
    table = hint_table(long_digits)
    record("decision table matches the enabled test inputs and outcomes exactly", {
        "every table row is a real test case": set(table) <= cases,
        "every test case is in the table": cases <= set(table),
        "no duplicate rows": len(table) == len(set(table)),
        "15 rows": len(table) == 15,
    }, table_rows=len(table), test_cases=len(cases),
       missing_from_table=sorted(map(str, cases - set(table))),
       not_a_test_case=sorted(map(str, set(table) - cases)))

    scenarios = [
        ("reference passes all enabled cases", [], 0),
        ("error checks in reverse order still pass (no ordering requirement)",
         ["--reference", str(INPUTS / "errors_reordered.sql")], 0),
        ("mutant without the 'span = 0 gives 1' rule fails",
         ["--reference", str(INPUTS / "no_empty_product.sql")], 1),
        ("learner stub is still unsolved", ["--reference", str(EXERCISE / "largest-series-product.sql")], 1),
        ("empty test selection", ["--only"], 2),
    ]
    with tempfile.TemporaryDirectory(prefix="r08-t040-check-") as tmp:
        tmp_root = Path(tmp)
        for name, extra, expect in scenarios:
            before = tree_hashes()
            proc = subprocess.run([sys.executable, str(RUNNER), "--json", "--tmp-root", str(tmp_root), *extra],
                                  capture_output=True, text=True, timeout=300)
            summary = json.loads(proc.stdout) if proc.stdout.strip() else None
            checks = {
                "exit status": proc.returncode == expect,
                "learner files unchanged": before == tree_hashes(),
                "temp files cleaned up": not any(tmp_root.iterdir()),
            }
            if expect == 0:
                checks["15 cases executed"] = bool(summary) and summary["executed"] == 15
            if "span = 0" in name and summary:
                checks["the two 0-span cases reject it"] = {f["name"] for f in summary["failed"]} == {
                    "reports 1 for empty string and empty product (0 span)",
                    "reports 1 for nonempty string and empty product (0 span)",
                }
            record(name, checks, args=[a.replace(str(REPO) + "/", "") for a in extra],
                   expected_exit=expect, actual_exit=proc.returncode, runner_summary=summary)

    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    sqlite_version = subprocess.run(["sqlite3", "--version"], capture_output=True, text=True).stdout.strip()
    (HERE / "versions.txt").write_text(
        f"python {platform.python_version()}\nsqlite3 {sqlite_version}\nplatform {platform.platform()}\n")
    print("all checks passed" if all_ok else "SOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
