#!/usr/bin/env python3

"""Focused verification for R08-T052."""

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/word-count"
REUSABLE_CHECK = ROOT / "tools/course_checks/r08-t052.py"


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def reference_check() -> int:
    config = json.loads((EXERCISE / ".meta/config.json").read_text(encoding="utf-8"))
    solution = config["files"]["solution"]
    test = config["files"]["test"]
    example = config["files"]["example"]
    if not all(len(files) == 1 for files in (solution, test, example)):
        fail("word-count config must resolve one solution, test, and example file")

    with tempfile.TemporaryDirectory(prefix="r08-t052-reference-") as tmp:
        scratch = pathlib.Path(tmp) / "word-count"
        shutil.copytree(EXERCISE, scratch)

        stub_path = scratch / solution[0]
        stub = stub_path.read_text(encoding="utf-8")
        reference = (scratch / example[0]).read_text(encoding="utf-8")
        if stub == reference:
            fail("learner solution unexpectedly matches the reference")
        stub_path.write_text(reference, encoding="utf-8")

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
        passed = sum(row.get("status") == "pass" for row in rows)
        if passed != len(rows):
            failures = [
                f"{row.get('description', '<unknown>')}: "
                f"{row.get('message') or row.get('status')}"
                for row in rows
                if row.get("status") != "pass"
            ]
            fail(f"{passed}/{len(rows)} passed; " + "; ".join(failures))

        print(f"PASS: reference implementation passed {passed}/{len(rows)} test entries")
        return len(rows)


def main() -> int:
    test_count = reference_check()

    child = subprocess.run(
        ["python3.12", str(REUSABLE_CHECK)],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    print(child.stdout, end="")
    if child.returncode != 0:
        print(child.stderr, end="", file=sys.stderr)
        fail("reproducibility check failed")

    print(f"PASS: R08-T052 checks completed with {test_count} enabled cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
