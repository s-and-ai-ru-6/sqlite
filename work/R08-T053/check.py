#!/usr/bin/env python3

"""Mutation-driven focused verification for R08-T053."""

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/robot-simulator"
TARGET_UUID = "f0dc2388-cddc-4f83-9bed-bcf46b8fc7b8"
ORIGINAL_ROW = "('north', 0, 'y', 1)"
MUTANT_ROW = "('north', 0, 'y', 2)"


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def run_reference(scratch: pathlib.Path, solution_name: str, test_name: str) -> list:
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


def assert_all_pass(rows: list) -> int:
    passed = sum(row.get("status") == "pass" for row in rows)
    if passed != len(rows):
        failures = [
            f"{row.get('description', '<unknown>')}: "
            f"{row.get('message') or row.get('status')}"
            for row in rows
            if row.get("status") != "pass"
        ]
        fail(f"original reference passed {passed}/{len(rows)}: " + "; ".join(failures))
    return len(rows)


def main() -> int:
    config = json.loads((EXERCISE / ".meta/config.json").read_text(encoding="utf-8"))
    solution = config["files"]["solution"]
    test = config["files"]["test"]
    example = config["files"]["example"]
    if not all(len(files) == 1 for files in (solution, test, example)):
        fail("robot-simulator config must resolve one solution, test, and example file")

    with tempfile.TemporaryDirectory(prefix="r08-t053-original-") as tmp:
        original = pathlib.Path(tmp) / "robot-simulator"
        shutil.copytree(EXERCISE, original)
        solution_path = original / solution[0]
        learner_stub = solution_path.read_text(encoding="utf-8")
        reference = (original / example[0]).read_text(encoding="utf-8")
        if learner_stub == reference:
            fail("learner solution unexpectedly matches the reference")
        solution_path.write_text(reference, encoding="utf-8")
        original_rows = run_reference(original, solution[0], test[0])
        original_count = assert_all_pass(original_rows)
        print(
            f"PASS: original reference passed {original_count}/{original_count} "
            "test entries"
        )

    with tempfile.TemporaryDirectory(prefix="r08-t053-mutant-") as tmp:
        mutant = pathlib.Path(tmp) / "robot-simulator"
        shutil.copytree(EXERCISE, mutant)
        solution_path = mutant / solution[0]
        learner_stub = solution_path.read_text(encoding="utf-8")
        reference = (mutant / example[0]).read_text(encoding="utf-8")
        if learner_stub == reference:
            fail("learner solution unexpectedly matches the reference")
        if reference.count(ORIGINAL_ROW) != 1:
            fail("expected exactly one north advance mapping in the reference")
        mutated = reference.replace(ORIGINAL_ROW, MUTANT_ROW)
        solution_path.write_text(mutated, encoding="utf-8")

        mutant_rows = run_reference(mutant, solution[0], test[0])
        output = (
            mutant / "output.json"
        ).read_text(encoding="utf-8")
        rows = json.loads(output)
        target = next(
            (row for row in rows if row.get("description") == "facing north increments Y"),
            None,
        )
        if target is None:
            fail("mutant output omitted the north-advance test")
        if target.get("status") == "pass":
            fail("mutant north advance was not rejected")

        print(
            "PASS: mutant with north increment 2 was rejected by "
            "the existing north-advance test"
        )
        print(
            f"PASS: {sum(row.get('status') == 'pass' for row in rows)}"
            f"/{len(rows)} mutant entries pass; target status={target['status']}"
        )

    print("PASS: R08-T053 mutation check completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
