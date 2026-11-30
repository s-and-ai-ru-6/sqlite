#!/usr/bin/env python3
"""R08-T036 check: two approaches to square-root.

- The reference (.meta/example.sql, Newton iteration) and the alternative
  (work/R08-T036/alternative.sql, binary search) both pass every enabled case,
  each substituted only into a temporary copy of the exercise.
- The harness rejects a broken solution, a zero-test run and the unsolved stub.
- Both agree on every perfect square 1..3000**2 and on a few large ones.
- The worked traces and the row-count table in .docs/hints.md match what the two
  iteration rules actually produce.

Usage: python3 work/R08-T036/check.py   (writes work/R08-T036/evidence.json)
"""

SLUG = "square-root"

import json
import platform
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EXERCISE = REPO / "exercises" / "practice" / SLUG
WORK = Path(__file__).resolve().parent


class CheckFailed(Exception):
    """Raised when an assertion of this check does not hold."""


def require(condition, message):
    if not condition:
        raise CheckFailed(message)


def exercise_files(exercise=EXERCISE):
    """Resolve solution/test/example paths from .meta/config.json (no guessing)."""
    config = json.loads((exercise / ".meta" / "config.json").read_text())
    root = exercise.resolve()
    resolved = {}
    for role in ("solution", "test", "example"):
        entries = config["files"].get(role, [])
        require(len(entries) == 1, f"expected exactly one {role} file, got {entries}")
        path = (exercise / entries[0]).resolve()
        require(path.is_relative_to(root), f"{role} path {entries[0]} leaves the exercise")
        require(path.is_file(), f"{role} file {entries[0]} does not exist")
        resolved[role] = entries[0]
    return resolved


def enabled_uuids(exercise=EXERCISE):
    """Same selection rule as bin/generate_tests: included and not reimplemented."""
    with open(exercise / ".meta" / "tests.toml", "rb") as f:
        tests = tomllib.load(f)
    reimplemented = {
        t["reimplements"] for t in tests.values()
        if t.get("include", True) and "reimplements" in t
    }
    return [u for u, t in tests.items() if t.get("include", True) and u not in reimplemented]


def tool_versions():
    sqlite = subprocess.run(["sqlite3", "--version"], capture_output=True, text=True)
    return {
        "sqlite3": sqlite.stdout.strip(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
    }


def run_suite(solution_sql, overrides=None):
    """Copy the exercise (dotfiles included) to a temp dir, put `solution_sql` in the
    solution file of the copy only, and run `sqlite3 -bail < <slug>_test.sql` there."""
    files = exercise_files()
    with tempfile.TemporaryDirectory(prefix=f"{SLUG}-") as tmp:
        copy = Path(tmp) / SLUG
        shutil.copytree(EXERCISE, copy)  # copytree keeps .meta/ and .docs/
        (copy / files["solution"]).write_text(solution_sql)
        for name, text in (overrides or {}).items():
            (copy / name).write_text(text)
        with open(copy / files["test"], "rb") as stdin:
            proc = subprocess.run(["sqlite3", "-bail"], stdin=stdin, cwd=copy,
                                  capture_output=True, text=True, timeout=120)
        output = copy / "output.json"
        raw = output.read_text() if output.exists() else ""
        results = json.loads(raw) if raw.strip() else []
    return {"returncode": proc.returncode, "stderr": proc.stderr.strip(), "results": results}


def evaluate(run, expected_count):
    """Turn a run into pass/fail. Exit status alone is not trusted."""
    require(run["returncode"] == 0,
            f"sqlite3 exited with {run['returncode']}: {run['stderr'][:300]}")
    results = run["results"]
    require(len(results) > 0, "zero test cases were executed")
    require(len(results) == expected_count,
            f"executed {len(results)} cases, tests.toml enables {expected_count}")
    failing = [r for r in results if r.get("status") != "pass"]
    require(not failing, f"{len(failing)} case(s) failed: "
            + "; ".join(f"{r['description']}: {r.get('message')}" for r in failing[:5]))
    return len(results)


def rejects(run, expected_count):
    """True when evaluate() refuses this run (used for negative controls)."""
    try:
        evaluate(run, expected_count)
    except CheckFailed as e:
        return str(e)
    return None


def harness_controls(expected_count):
    """The harness must fail on a broken solution, a zero-test run and the unsolved stub."""
    files = exercise_files()
    stub = (EXERCISE / files["solution"]).read_text()
    example = (EXERCISE / files["example"]).read_text()
    # Same schema, no INSERT: a run that executes zero cases.
    empty_test_table = (EXERCISE / "create_test_table.sql").read_text().split("INSERT INTO")[0]
    controls = {
        "non_zero_child_exit": run_suite("SELECT * FROM table_that_does_not_exist;"),
        "zero_test_run": run_suite(example, {"create_test_table.sql": empty_test_table}),
        "unsolved_stub": run_suite(stub),
    }
    report = {}
    for name, run in controls.items():
        reason = rejects(run, expected_count)
        require(reason, f"harness control '{name}' was not rejected")
        report[name] = reason
    stub_passes = sum(r.get("status") == "pass" for r in controls["unsolved_stub"]["results"])
    report["unsolved_stub_passing_cases"] = stub_passes
    return report


def run_sql(script, cwd=None):
    proc = subprocess.run(["sqlite3", "-bail"], input=script, cwd=cwd,
                          capture_output=True, text=True, timeout=300)
    require(proc.returncode == 0, f"sqlite3 failed: {proc.stderr.strip()[:300]}")
    return proc.stdout


def write_evidence(evidence):
    evidence["tools"] = tool_versions()
    (WORK / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")


def main(task):
    try:
        task()
    except CheckFailed as e:
        print(f"FAIL: {e}")
        sys.exit(1)
    print("OK")


import re

NEWTON_TRACE = """
WITH RECURSIVE isqrt (number, approx) AS (
  VALUES ({n}, {n})
  UNION ALL
  SELECT number, (number / approx + approx) / 2 FROM isqrt
  WHERE approx * approx != number AND approx > 1
)
SELECT approx FROM isqrt LIMIT {limit};
"""
BINARY_TRACE = """
WITH RECURSIVE search (lo, hi) AS (
  VALUES (1, {n})
  UNION ALL
  SELECT IIF(((lo + hi) / 2) * ((lo + hi) / 2) < {n}, (lo + hi) / 2 + 1, lo),
         IIF(((lo + hi) / 2) * ((lo + hi) / 2) < {n}, hi, (lo + hi) / 2)
  FROM search WHERE lo < hi
)
SELECT '[' || lo || ',' || hi || ']' FROM search LIMIT {limit};
"""
LARGE = [10**6, 12345**2, 999_999**2, 10**12, 3_037_000_499**2]


def trace(template, n, limit=1000):
    return run_sql(template.format(n=n, limit=limit)).split()


def solve_all(solution_sql, radicands):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "data.csv").write_text("".join(f'{n},""\n' for n in radicands))
        shutil.copy(EXERCISE / "create_fixture.sql", tmp)
        out = run_sql(".read ./create_fixture.sql\n" + solution_sql
                      + '\n.mode json\nSELECT radicand, result FROM "square-root";\n', cwd=tmp)
    return {row["radicand"]: row["result"] for row in json.loads(out)}


def task():
    files = exercise_files()
    expected_count = len(enabled_uuids())
    reference_sql = (EXERCISE / files["example"]).read_text()
    alternative_sql = (WORK / "alternative.sql").read_text()

    runs = {}
    for name, sql in (("reference (newton)", reference_sql),
                      ("alternative (binary search)", alternative_sql)):
        run = run_suite(sql)
        executed = evaluate(run, expected_count)
        runs[name] = run["results"]
        print(f"{name}: {executed}/{expected_count} enabled cases pass")
    controls = harness_controls(expected_count)
    require(controls["unsolved_stub_passing_cases"] == 0, "learner stub passes some cases")
    print("harness rejects: broken SQL, zero-test run, unsolved stub (0 cases pass)")

    radicands = [k * k for k in range(1, 3001)] + LARGE
    newton = solve_all(reference_sql, radicands)
    binary = solve_all(alternative_sql, radicands)
    disagree = [n for n in radicands if newton[n] != binary[n]]
    require(not disagree, f"approaches disagree on {disagree[:5]}")
    wrong = [n for n in radicands if newton[n] * newton[n] != n]
    require(not wrong, f"wrong roots for {wrong[:5]}")
    print(f"both approaches agree on {len(radicands)} perfect squares (up to {max(radicands)})")

    hints = (EXERCISE / ".docs" / "hints.md").read_text()
    published = dict(re.findall(r"^(newton|binary) 196: (.+)$", hints, re.M))
    require(published.get("newton") == " -> ".join(trace(NEWTON_TRACE, 196)),
            "newton trace in hints.md does not match")
    require(published.get("binary") == " -> ".join(trace(BINARY_TRACE, 196)),
            "binary trace in hints.md does not match")
    table = re.findall(r"^\| (\d+) \| (\d+) \| (\d+) \|$", hints, re.M)
    require(len(table) == 4, f"expected 4 rows in the hints table, found {len(table)}")
    counts = []
    for n, newton_rows, binary_rows in table:
        actual = (len(trace(NEWTON_TRACE, int(n))), len(trace(BINARY_TRACE, int(n))))
        require(actual == (int(newton_rows), int(binary_rows)),
                f"hints table row for {n} says {newton_rows}/{binary_rows}, actual {actual}")
        counts.append({"radicand": int(n), "newton_rows": actual[0], "binary_rows": actual[1]})
    oscillation = trace(NEWTON_TRACE, 8, limit=6)
    require(oscillation == ["8", "4", "3", "2", "3", "2"], f"newton on 8: {oscillation}")
    require(trace(BINARY_TRACE, 8)[-1] == "[3,3]", "binary search on 8 did not stop at 3")
    print("hints.md traces, row-count table and the non-square example are reproduced")

    write_evidence({
        "task": "R08-T036",
        "exercise": f"exercises/practice/{SLUG}",
        "files_from_config": files,
        "enabled_cases": expected_count,
        "executed_cases": expected_count,
        "results": runs,
        "harness_controls": controls,
        "agreement": {"radicands_checked": len(radicands), "large": {
            str(n): {"newton": newton[n], "binary": binary[n]} for n in LARGE}},
        "worked_example_196": {"newton": trace(NEWTON_TRACE, 196),
                               "binary": trace(BINARY_TRACE, 196)},
        "row_counts": counts,
        "newton_on_non_square_8_first_6": oscillation,
    })


if __name__ == "__main__":
    main(task)
