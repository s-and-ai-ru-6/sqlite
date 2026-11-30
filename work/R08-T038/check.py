#!/usr/bin/env python3
"""R08-T038 check: scrabble-score file metadata.

- The reference passes every enabled case in a temporary copy of the exercise (paths
  from .meta/config.json), and the harness rejects a broken solution, a zero-test run
  and the unsolved stub.
- tools/course_checks/r08-t038.py passes on the real metadata and fails, for the
  intended reason only, on three broken copies: missing reference, missing test
  script, and an example path outside the exercise.
- docs/maintenance/scrabble-score.md names the real stub, reference and test paths.

Usage: python3 work/R08-T038/check.py   (writes work/R08-T038/evidence.json)
"""

SLUG = "scrabble-score"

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


VALIDATOR = REPO / "tools" / "course_checks" / "r08-t038.py"


def validate(exercise_dir):
    proc = subprocess.run([sys.executable, str(VALIDATOR), str(exercise_dir)],
                          capture_output=True, text=True, timeout=60)
    report = json.loads(proc.stdout) if proc.stdout.strip() else None
    return proc.returncode, report


def broken_copy(tmp, name, mutate):
    copy = Path(tmp) / name / SLUG
    shutil.copytree(EXERCISE, copy)
    mutate(copy)
    return copy


def point_example_outside(copy):
    config_path = copy / ".meta" / "config.json"
    config = json.loads(config_path.read_text())
    # Exists, but belongs to another exercise: only the location is wrong.
    config["files"]["example"] = ["../pig-latin/.meta/example.sql"]
    config_path.write_text(json.dumps(config, indent=2))
    shutil.copytree(EXERCISE.parent / "pig-latin", copy.parent / "pig-latin")


FIXTURES = {
    "missing-reference": (lambda c: (c / ".meta" / "example.sql").unlink(),
                          {"role": "example", "path": ".meta/example.sql", "reason": "missing"}),
    "missing-test": (lambda c: (c / f"{SLUG}_test.sql").unlink(),
                     {"role": "test", "path": f"{SLUG}_test.sql", "reason": "missing"}),
    "outside-exercise": (point_example_outside,
                         {"role": "example", "path": "../pig-latin/.meta/example.sql",
                          "reason": "outside-exercise"}),
}


def task():
    files = exercise_files()
    expected_count = len(enabled_uuids())
    run = run_suite((EXERCISE / files["example"]).read_text())
    executed = evaluate(run, expected_count)
    print(f"reference: {executed}/{expected_count} enabled cases pass")
    controls = harness_controls(expected_count)
    require(controls["unsolved_stub_passing_cases"] == 0, "learner stub passes some cases")
    print("harness rejects: broken SQL, zero-test run, unsolved stub (0 cases pass)")

    code, real = validate(EXERCISE)
    require(code == 0 and real and not real["problems"], f"real metadata rejected: {real}")
    reached = {r["file"] for r in real["reached_by_test"]}
    require({"create_fixture.sql", "create_test_table.sql", "data.csv",
             files["solution"]} <= reached, f"test script wiring not followed: {reached}")
    print("validator: real config.json passes; test script reaches "
          + ", ".join(sorted(reached)))

    fixtures = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, (mutate, expected) in FIXTURES.items():
            code, report = validate(broken_copy(tmp, name, mutate))
            require(code == 1, f"{name}: validator exited {code}, expected 1")
            require(report["problems"] == [expected],
                    f"{name}: expected only {expected}, got {report['problems']}")
            fixtures[name] = {"exit_code": code, "problems": report["problems"]}
            print(f"validator rejects {name}: {expected['reason']} ({expected['path']})")

    doc = (REPO / "docs" / "maintenance" / f"{SLUG}.md").read_text()
    for path in (files["solution"], files["test"], files["example"], "create_test_table.sql"):
        require(f"`{path}`" in doc, f"maintenance doc does not name {path}")
    require("generated" in doc.lower(), "maintenance doc does not mark generated files")

    write_evidence({
        "task": "R08-T038",
        "exercise": f"exercises/practice/{SLUG}",
        "files_from_config": files,
        "enabled_cases": expected_count,
        "executed_cases": executed,
        "results": run["results"],
        "harness_controls": controls,
        "validator_real_metadata": real,
        "validator_fixtures": fixtures,
    })


if __name__ == "__main__":
    main(task)
