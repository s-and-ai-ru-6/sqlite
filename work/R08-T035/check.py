#!/usr/bin/env python3
"""R08-T035 check: cost of the isbn-verifier reference.

1. Correctness first: the reference must pass every enabled case in a temporary copy
   of the exercise, and the harness must reject bad runs.
2. Operation counts: SQLite's own "Virtual Machine Steps" counter for each statement
   of the reference, for single rows of each kind and for 1k/10k/100k rows.
3. Timing: 5 repetitions per size, median of the time spent inside the two UPDATE
   statements (`.timer`) kept apart from the whole process time (startup + CSV import).
   Every generated ISBN is checked against a Python oracle before any timing is used.

Usage: python3 work/R08-T035/check.py   (writes work/R08-T035/evidence.json)
"""

SLUG = "isbn-verifier"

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


import random
import re
import statistics
import time

SIZES = [1_000, 10_000, 100_000]
REPETITIONS = 5
VM_STEPS = re.compile(r"Virtual Machine Steps:\s+(\d+)")
RUN_TIME = re.compile(r"Run Time: real ([0-9.]+)")


def oracle(isbn):
    """Independent ISBN-10 rule from the instructions."""
    digits = isbn.replace("-", "")
    if not re.fullmatch(r"[0-9]{9}[0-9X]", digits):
        return False
    values = [10 if c == "X" else int(c) for c in digits]
    return sum(v * w for v, w in zip(values, range(10, 0, -1))) % 11 == 0


def make_valid_isbn(rng, dashed):
    body = [rng.randrange(10) for _ in range(9)]
    check = (-sum(d * w for d, w in zip(body, range(10, 1, -1)))) % 11
    text = "".join(map(str, body)) + ("X" if check == 10 else str(check))
    if dashed:
        text = f"{text[0]}-{text[1:4]}-{text[4:9]}-{text[9]}"
    return text


def profile(isbns, example_sql):
    """Load rows, run the reference with .stats/.timer, return steps, times and results."""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "data.csv").write_text("".join(f'"{i}",""\n' for i in isbns))
        shutil.copy(EXERCISE / "create_fixture.sql", tmp)
        (Path(tmp) / "reference.sql").write_text(example_sql)
        script = (".read ./create_fixture.sql\n.stats on\n.timer on\n"
                  ".read ./reference.sql\n.timer off\n.stats off\n"
                  ".mode json\n.once ./results.json\nSELECT isbn, result FROM \"isbn-verifier\";\n")
        start = time.perf_counter()
        out = run_sql(script, cwd=tmp)
        wall = time.perf_counter() - start
        rows = json.loads((Path(tmp) / "results.json").read_text())
    steps = [int(s) for s in VM_STEPS.findall(out)]
    times = [float(t) for t in RUN_TIME.findall(out)]
    require(len(steps) == 2 and len(times) == 2,
            f"expected stats for the 2 UPDATE statements, got {len(steps)}/{len(times)}")
    return {"vm_steps": steps, "update_seconds": sum(times), "wall_seconds": wall,
            "results": rows}


def startup_seconds():
    samples = []
    for _ in range(REPETITIONS):
        start = time.perf_counter()
        run_sql("SELECT 1;\n")
        samples.append(time.perf_counter() - start)
    return statistics.median(samples)


def task():
    files = exercise_files()
    expected_count = len(enabled_uuids())
    example_sql = (EXERCISE / files["example"]).read_text()

    run = run_suite(example_sql)
    executed = evaluate(run, expected_count)
    print(f"reference: {executed}/{expected_count} enabled cases pass")
    controls = harness_controls(expected_count)
    print("harness rejects: broken SQL, zero-test run, unsolved stub "
          f"({controls['unsolved_stub_passing_cases']} stub cases pass)")

    # Per-row operation table: one row of each kind, with fixed length.
    kinds = {
        "valid, dashed": "3-598-21508-8",
        "valid, no dashes": "3598215088",
        "valid, X check digit": "3-598-21507-X",
        "wrong check digit": "3-598-21508-9",
        "rejected by GLOB (bad character)": "3-598-P1581-X",
        "rejected by GLOB (too short)": "00",
    }
    per_row = {}
    for kind, isbn in kinds.items():
        p = profile([isbn], example_sql)
        got = bool(p["results"][0]["result"])
        require(got == oracle(isbn), f"{kind}: reference says {got} for {isbn}")
        per_row[kind] = {"isbn": isbn, "glob_update_steps": p["vm_steps"][0],
                         "checksum_update_steps": p["vm_steps"][1]}

    rng = random.Random(35)
    startup = startup_seconds()
    scaling = []
    for size in SIZES:
        isbns = [make_valid_isbn(rng, dashed=i % 2 == 0) for i in range(size)]
        require(all(oracle(i) for i in isbns), "generator produced an invalid ISBN")
        samples = []
        for rep in range(REPETITIONS):
            p = profile(isbns, example_sql)
            if rep == 0:  # correctness before timing
                wrong = [r for r in p["results"] if not r["result"]]
                require(len(p["results"]) == size and not wrong,
                        f"size {size}: {len(wrong)} valid ISBNs rejected")
            samples.append(p)
        steps = {tuple(s["vm_steps"]) for s in samples}
        require(len(steps) == 1, f"VM steps differ between repetitions: {steps}")
        total_steps = sum(samples[0]["vm_steps"])
        update = statistics.median(s["update_seconds"] for s in samples)
        wall = statistics.median(s["wall_seconds"] for s in samples)
        scaling.append({
            "rows": size, "repetitions": REPETITIONS,
            "vm_steps": samples[0]["vm_steps"], "vm_steps_per_row": total_steps / size,
            "median_update_seconds": round(update, 6),
            "median_wall_seconds": round(wall, 6),
            "median_outside_updates_seconds": round(wall - update, 6),
            "update_samples": [round(s["update_seconds"], 6) for s in samples],
        })
        print(f"{size:>7} rows: {total_steps:>9} VM steps ({total_steps / size:.2f}/row), "
              f"update median {update * 1000:.1f} ms, process median {wall * 1000:.1f} ms")

    per_row_steps = [s["vm_steps_per_row"] for s in scaling]
    require(max(per_row_steps) - min(per_row_steps) < 1,
            f"VM steps per row are not constant across sizes: {per_row_steps}")
    print(f"process startup (SELECT 1) median: {startup * 1000:.1f} ms")

    write_evidence({
        "task": "R08-T035",
        "exercise": f"exercises/practice/{SLUG}",
        "files_from_config": files,
        "enabled_cases": expected_count,
        "executed_cases": executed,
        "results": run["results"],
        "harness_controls": controls,
        "input_size_definition": "number of rows (ISBN strings) in the isbn-verifier table; "
                                 "each valid ISBN has exactly 10 symbols plus at most 3 dashes",
        "per_row_operations": per_row,
        "scaling": scaling,
        "median_process_startup_seconds": round(startup, 6),
        "generator_seed": 35,
    })


if __name__ == "__main__":
    main(task)
