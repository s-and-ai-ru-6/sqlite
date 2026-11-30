#!/usr/bin/env python3

"""Verify that the word-count generated files round-trip reproducibly."""

import pathlib
import shutil
import subprocess
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
EXERCISE = "exercises/practice/word-count"


def generated_copy() -> tuple[str, str]:
    with tempfile.TemporaryDirectory(prefix="r08-t052-") as tmp:
        copy = pathlib.Path(tmp) / "sqlite"
        shutil.copytree(
            ROOT,
            copy,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
        )
        subprocess.run(
            ["python3.12", "bin/generate_tests", EXERCISE],
            cwd=copy,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        exercise = copy / EXERCISE
        return (
            (exercise / "create_test_table.sql").read_text(encoding="utf-8"),
            (exercise / "data.csv").read_text(encoding="utf-8"),
        )


def main() -> int:
    first = generated_copy()
    second = generated_copy()

    if first != second:
        print("FAIL: two generation runs produced different create_test_table.sql or data.csv")
        return 1

    print("PASS: two fresh copies generated identical create_test_table.sql and data.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
