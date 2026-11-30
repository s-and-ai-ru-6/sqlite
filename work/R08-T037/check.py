#!/usr/bin/env python3
"""R08-T037 check: SQLite row-ordering hint for house.

- The reference passes every enabled case in a temporary copy of the exercise, and
  the harness rejects a broken solution, a zero-test run and the unsolved stub.
- The two micro-examples in .docs/hints.md are extracted (each ```sql block and the
  ```text block after it), run with sqlite3, and their output must match the hint.
- The construct the hint is about (GROUP_CONCAT, as an aggregate and as a window
  function with ORDER BY) is present in the reference, and the reference really
  depends on row order: storing the verses in the opposite order (a change only in a
  scratch copy) makes the multi-verse cases fail.

Usage: python3 work/R08-T037/check.py   (writes work/R08-T037/evidence.json)
"""

SLUG = "house"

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

EXAMPLE_PAIR = re.compile(r"```sql\n(.*?)```\s*```text\n(.*?)```", re.S)


def task():
    files = exercise_files()
    expected_count = len(enabled_uuids())
    reference_sql = (EXERCISE / files["example"]).read_text()

    run = run_suite(reference_sql)
    executed = evaluate(run, expected_count)
    print(f"reference: {executed}/{expected_count} enabled cases pass")
    controls = harness_controls(expected_count)
    require(controls["unsolved_stub_passing_cases"] == 0, "learner stub passes some cases")
    print("harness rejects: broken SQL, zero-test run, unsolved stub (0 cases pass)")

    hints = (EXERCISE / ".docs" / "hints.md").read_text()
    pairs = EXAMPLE_PAIR.findall(hints)
    require(len(pairs) == 2, f"expected 2 micro-examples in hints.md, found {len(pairs)}")
    examples = []
    for sql, expected in pairs:
        actual = run_sql(sql)
        require(actual.strip() == expected.strip(),
                f"hint example output differs: hint {expected.strip()!r}, sqlite {actual.strip()!r}")
        examples.append({"sql": sql.strip(), "expected": expected.strip(), "actual": actual.strip()})
    require(examples[0]["actual"] != examples[1]["actual"],
            "the two examples must contrast (same rows, different order)")
    print(f"both hint examples reproduce: {examples[0]['actual']!r} vs {examples[1]['actual']!r}")

    compact = re.sub(r"\s+", " ", reference_sql)
    require("GROUP_CONCAT(sentence, ' ') OVER ( ORDER BY idx DESC" in compact,
            "reference no longer builds verses with an ordered GROUP_CONCAT window")
    require("GROUP_CONCAT(verse, CHAR(10)) FROM verses" in compact,
            "reference no longer joins verses with GROUP_CONCAT")
    require("GROUP_CONCAT" in hints and "OVER (ORDER BY idx" in hints,
            "hint does not name the construct used by the reference")

    flipped = reference_sql.replace("    ORDER BY\n      idx ASC\n  );", "    ORDER BY\n      idx DESC\n  );")
    require(flipped != reference_sql, "could not find the verse storage order in the reference")
    flipped_run = run_suite(flipped)
    require(flipped_run["returncode"] == 0, "flipped copy did not run")
    flipped_fail = [r["description"] for r in flipped_run["results"] if r["status"] != "pass"]
    require(flipped_fail, "storage order made no difference; the hint's claim is not shown")
    print(f"storing verses in reverse order breaks {len(flipped_fail)} case(s): "
          + ", ".join(flipped_fail))

    write_evidence({
        "task": "R08-T037",
        "exercise": f"exercises/practice/{SLUG}",
        "files_from_config": files,
        "enabled_cases": expected_count,
        "executed_cases": executed,
        "results": run["results"],
        "harness_controls": controls,
        "hint_examples": examples,
        "reference_with_verses_stored_in_reverse": {
            "failing_cases": flipped_fail,
            "results": flipped_run["results"],
        },
    })


if __name__ == "__main__":
    main(task)
