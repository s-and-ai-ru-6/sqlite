#!/usr/bin/env python3

"""Verify that the Bob reference refactor preserves all test outputs."""

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/bob"


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def run_example(solution_name: str, test_name: str, example_name: str) -> list:
    with tempfile.TemporaryDirectory(prefix="r08-t054-bob-") as tmp:
        scratch = pathlib.Path(tmp) / "bob"
        shutil.copytree(EXERCISE, scratch)
        solution_path = scratch / solution_name
        learner_stub = solution_path.read_text(encoding="utf-8")
        example = (scratch / example_name).read_text(encoding="utf-8")
        if learner_stub == example:
            fail("learner solution unexpectedly matches the reference")
        solution_path.write_text(example, encoding="utf-8")

        test_path = scratch / test_name
        with test_path.open("rb") as test_input:
            child = subprocess.run(
                ["sqlite3", "-bail", "-batch"],
                stdin=test_input,
                cwd=scratch,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        if child.returncode != 0:
            fail(
                f"sqlite3 exited {child.returncode}: "
                f"{child.stderr.decode('utf-8', 'replace')}"
            )
        output_path = scratch / "output.json"
        if not output_path.exists():
            fail("sqlite3 did not produce output.json")
        try:
            rows = json.loads(output_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            fail(f"output.json is invalid JSON: {error}")
        if not isinstance(rows, list) or not rows:
            fail("output.json contains zero test entries")
        return rows


def assert_outputs(rows: list, label: str) -> int:
    passed = sum(row.get("status") == "pass" for row in rows)
    if passed != len(rows):
        failures = [
            f"{row.get('name', row.get('description', '<unknown>'))}: "
            f"{row.get('message') or row.get('status')}"
            for row in rows
            if row.get("status") != "pass"
        ]
        fail(f"{label} passed {passed}/{len(rows)}: " + "; ".join(failures))
    print(f"PASS: {label} passed {passed}/{len(rows)} test entries")
    return len(rows)


def main() -> int:
    config = json.loads((EXERCISE / ".meta/config.json").read_text(encoding="utf-8"))
    solution = config["files"]["solution"]
    test = config["files"]["test"]
    example = config["files"]["example"]
    if not all(len(files) == 1 for files in (solution, test, example)):
        fail("bob config must resolve one solution, test, and example file")

    original_example = (EXERCISE / example[0]).read_text(encoding="utf-8")
    if "classified" not in original_example or "is_empty_after_trim" not in original_example:
        fail("refactored example markers are missing")

    refactored_rows = run_example(
        solution[0],
        test[0],
        example[0],
    )
    assert_outputs(refactored_rows, "refactored reference")

    git_show = subprocess.run(
        ["git", "show", "HEAD:exercises/practice/bob/.meta/example.sql"],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if git_show.returncode != 0:
        fail("could not obtain the before-refactor example from HEAD")
    original = git_show.stdout
    if "classified" in original or "is_empty_after_trim" in original:
        fail("HEAD does not contain the pre-refactor example")

    with tempfile.TemporaryDirectory(prefix="r08-t054-before-") as tmp:
        scratch = pathlib.Path(tmp) / "bob"
        shutil.copytree(EXERCISE, scratch)
        (scratch / example[0]).write_text(original, encoding="utf-8")
        (scratch / solution[0]).write_text(original, encoding="utf-8")
        test_path = scratch / test[0]
        with test_path.open("rb") as test_input:
            child = subprocess.run(
                ["sqlite3", "-bail", "-batch"],
                stdin=test_input,
                cwd=scratch,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        if child.returncode != 0:
            fail(
                f"before-refactor sqlite3 exited {child.returncode}: "
                f"{child.stderr.decode('utf-8', 'replace')}"
            )
        try:
            before_rows = json.loads(
                (scratch / "output.json").read_text(encoding="utf-8")
            )
        except json.JSONDecodeError as error:
            fail(f"before-refactor output.json is invalid JSON: {error}")

    assert_outputs(before_rows, "before-refactor reference")

    before_status = [(row.get("name"), row.get("status")) for row in before_rows]
    after_status = [(row.get("name"), row.get("status")) for row in refactored_rows]
    if before_status != after_status:
        fail("before/after test status sequences differ")

    print("PASS: before/after outputs agree on every enabled Bob case")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
