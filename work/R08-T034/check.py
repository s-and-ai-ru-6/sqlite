#!/usr/bin/env python3
"""R08-T034 check: pig-latin reference refactor.

Runs the exercise's own test script against the refactored reference in a temporary
copy, proves the harness rejects bad runs, and compares the reference before and after
the refactor on every enabled case plus extra words. Writes work/R08-T034/evidence.json.

Usage: python3 work/R08-T034/check.py
"""

SLUG = "pig-latin"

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


# Words outside the test data that exercise each rule, including edge cases of the
# changed branch: leading y, no vowel at all, and long consonant runs.
EXTRA_WORDS = [
    "psst", "ylang", "yes", "strengths", "schmaltz", "spry", "quiet", "squeal",
    "aquarium", "xenophobia", "ytterbium", "rhythms", "crwth", "bcd", "a", "y",
    "thy", "queue", "bob", "tsktsk",
]


def translate(example_sql, phrases):
    """Run a reference on the given phrases and return {phrase: result}."""
    with tempfile.TemporaryDirectory() as tmp:
        data = "".join(f'"{p}",""\n' for p in phrases)
        (Path(tmp) / "data.csv").write_text(data)
        shutil.copy(EXERCISE / "create_fixture.sql", tmp)
        out = run_sql(".read ./create_fixture.sql\n" + example_sql
                      + '\n.mode json\nSELECT phrase, result FROM "pig-latin";\n', cwd=tmp)
    return {row["phrase"]: row["result"] for row in json.loads(out)}


def test_phrases():
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(EXERCISE / "create_test_table.sql", tmp)
        out = run_sql(".read ./create_test_table.sql\n.mode json\n"
                      "SELECT phrase, expected FROM tests;\n", cwd=tmp)
    return {row["phrase"]: row["expected"] for row in json.loads(out)}


def task():
    files = exercise_files()
    expected_count = len(enabled_uuids())
    after_sql = (EXERCISE / files["example"]).read_text()
    before_sql = (WORK / "example.before.sql").read_text()

    after_run = run_suite(after_sql)
    executed = evaluate(after_run, expected_count)
    print(f"refactored reference: {executed}/{expected_count} enabled cases pass")
    before_executed = evaluate(run_suite(before_sql), expected_count)
    print(f"original reference:   {before_executed}/{expected_count} enabled cases pass")

    controls = harness_controls(expected_count)
    require(controls["unsolved_stub_passing_cases"] == 0, "learner stub passes some cases")
    print("harness rejects: broken SQL, zero-test run, unsolved stub (0 cases pass)")

    cases = test_phrases()
    inputs = list(cases) + EXTRA_WORDS
    before = translate(before_sql, inputs)
    after = translate(after_sql, inputs)
    comparison = [
        {"input": p, "expected": cases.get(p), "before": before[p], "after": after[p]}
        for p in inputs
    ]
    diffs = [c for c in comparison if c["before"] != c["after"]]
    require(not diffs, f"before/after disagree: {diffs[:5]}")
    wrong = [c for c in comparison if c["expected"] is not None and c["after"] != c["expected"]]
    require(not wrong, f"refactor gives wrong answers: {wrong[:5]}")
    print(f"before/after agree on {len(cases)} test phrases and {len(EXTRA_WORDS)} extra words")

    write_evidence({
        "task": "R08-T034",
        "exercise": f"exercises/practice/{SLUG}",
        "files_from_config": files,
        "enabled_cases": expected_count,
        "executed_cases": executed,
        "results": after_run["results"],
        "harness_controls": controls,
        "before_after": comparison,
    })


if __name__ == "__main__":
    main(task)
