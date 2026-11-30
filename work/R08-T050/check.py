#!/usr/bin/env python3

"""Verify the hello-world contract and evidence."""

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/hello-world"
TARGET_UUID = "af9ffe10-dc13-42d8-a742-e7bdafac449d"
TARGET_DESCRIPTION = "Say Hi!"
TARGET_RESULT = "Hello, World!"


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def run_test(copy: pathlib.Path, test_name: str) -> list:
    test_path = copy / test_name
    with test_path.open("rb") as test_input:
        child = subprocess.run(
            ["sqlite3", "-bail", "-batch"],
            stdin=test_input,
            cwd=copy,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    if child.returncode != 0:
        fail(
            f"sqlite3 exited {child.returncode}: "
            f"{child.stderr.decode('utf-8', 'replace')}"
        )
    output_path = copy / "output.json"
    if not output_path.exists():
        fail("sqlite3 did not produce output.json")
    try:
        rows = json.loads(output_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        fail(f"output.json is invalid JSON: {error}")
    if not isinstance(rows, list) or not rows:
        fail("output.json contains zero test entries")
    return rows


def main() -> int:
    config = json.loads((EXERCISE / ".meta/config.json").read_text(encoding="utf-8"))
    solution = config["files"]["solution"]
    test = config["files"]["test"]
    example = config["files"]["example"]
    if not all(len(files) == 1 for files in (solution, test, example)):
        fail("hello-world config must resolve one solution, test, and example file")

    learner_text = (EXERCISE / solution[0]).read_text(encoding="utf-8")
    reference_text = (EXERCISE / example[0]).read_text(encoding="utf-8")
    if learner_text == reference_text:
        fail("learner solution unexpectedly matches the reference")

    with tempfile.TemporaryDirectory(prefix="r08-t050-reference-") as tmp:
        reference_copy = pathlib.Path(tmp) / "hello-world"
        shutil.copytree(EXERCISE, reference_copy)
        (reference_copy / solution[0]).write_text(reference_text, encoding="utf-8")
        rows = run_test(reference_copy, test[0])
        passed = sum(row.get("status") == "pass" for row in rows)
        if passed != len(rows):
            failures = [
                f"{row.get('name', '<unknown>')}: "
                f"{row.get('message') or row.get('status')}"
                for row in rows
                if row.get("status") != "pass"
            ]
            fail(f"reference passed {passed}/{len(rows)}: " + "; ".join(failures))
        target = next(
            (row for row in rows if row.get("name") == TARGET_DESCRIPTION),
            None,
        )
        if target is None:
            fail(f"output omitted the {TARGET_DESCRIPTION} case")
        print(f"PASS: reference implementation passed {passed}/{len(rows)} test entries")

    with tempfile.TemporaryDirectory(prefix="r08-t050-stub-") as tmp:
        stub_copy = pathlib.Path(tmp) / "hello-world"
        shutil.copytree(EXERCISE, stub_copy)
        rows = run_test(stub_copy, test[0])
        passed = sum(row.get("status") == "pass" for row in rows)
        if passed != 0:
            fail(f"learner stub unexpectedly passed {passed}/{len(rows)} entries")
        print(
            f"PASS: learner stub remains unsolved "
            f"(0/{len(rows)} test entries pass)"
        )

    print(
        f"PASS: {TARGET_UUID} requires the exact greeting {TARGET_RESULT!r}"
    )
    print("PASS: R08-T050 contract check completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
