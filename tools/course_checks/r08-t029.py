#!/usr/bin/env python3
"""Isolated test runner for exercises/practice/tournament (R08-T029)."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class RunResult:
    exit_code: int
    executed_count: int
    passed_count: int
    failed_count: int
    error: str | None
    stub_sha256_before: str
    stub_sha256_after: str
    temp_dir_cleaned: bool
    tests: list[dict[str, Any]]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_config_paths(exercise_dir: Path) -> tuple[Path, Path, Path]:
    """Resolve solution, test, and example paths from .meta/config.json."""
    exercise_root = exercise_dir.resolve()
    config_path = exercise_root / ".meta" / "config.json"
    if not config_path.is_file():
        raise FileNotFoundError(f"Missing config.json: {config_path}")

    config_data = json.loads(config_path.read_text(encoding="utf-8"))
    files_obj = config_data.get("files")
    if not isinstance(files_obj, dict):
        raise ValueError("Metadata 'files' must be an object")

    def resolve_one(key: str) -> Path:
        entries = files_obj.get(key)
        if not isinstance(entries, list) or not entries or not isinstance(entries[0], str):
            raise ValueError(f"Missing or invalid 'files.{key}' in {config_path}")
        rel = Path(entries[0])
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError(f"Invalid relative path for '{key}': {entries[0]}")
        resolved = (exercise_root / rel).resolve()
        resolved.relative_to(exercise_root)
        if not resolved.is_file():
            raise FileNotFoundError(f"Declared file for '{key}' not found: {resolved}")
        return resolved

    solution_path = resolve_one("solution")
    test_path = resolve_one("test")
    example_key = "example" if "example" in files_obj else "exemplar"
    example_path = resolve_one(example_key)
    return solution_path, test_path, example_path


def run_isolated_test(
    exercise_dir: Path,
    override_solution_sql: str | None = None,
    empty_tests: bool = False,
) -> RunResult:
    """Run tournament tests in an isolated temp copy, hashing learner files before and after."""
    exercise_root = exercise_dir.resolve()
    solution_path, test_path, example_path = resolve_config_paths(exercise_root)

    solution_rel = solution_path.relative_to(exercise_root)
    test_rel = test_path.relative_to(exercise_root)
    example_rel = example_path.relative_to(exercise_root)

    stub_before = sha256_file(solution_path)
    temp_copy_path: Path | None = None
    exit_code = 1
    executed_count = 0
    passed_count = 0
    failed_count = 0
    error: str | None = None
    tests: list[dict[str, Any]] = []

    try:
        with tempfile.TemporaryDirectory(prefix="tournament_r08_t029_") as tmp_dir:
            temp_copy_path = Path(tmp_dir) / "tournament"
            shutil.copytree(exercise_root, temp_copy_path)

            if not (temp_copy_path / ".meta" / "config.json").is_file():
                raise RuntimeError("Dotfile .meta/config.json was not copied to temporary directory")

            temp_solution = temp_copy_path / solution_rel
            temp_test = temp_copy_path / test_rel
            temp_example = temp_copy_path / example_rel

            if override_solution_sql is not None:
                temp_solution.write_text(override_solution_sql, encoding="utf-8")
            else:
                shutil.copyfile(temp_example, temp_solution)

            if empty_tests:
                # Clear the tests table after create_test_table.sql loads it to simulate an empty test selection
                create_table_file = temp_copy_path / "create_test_table.sql"
                create_table_file.write_text(
                    create_table_file.read_text(encoding="utf-8") + "\nDELETE FROM tests;\n",
                    encoding="utf-8",
                )

            with temp_test.open("r", encoding="utf-8") as test_fh:
                proc = subprocess.run(
                    ["sqlite3", "-bail"],
                    stdin=test_fh,
                    cwd=temp_copy_path,
                    capture_output=True,
                    text=True,
                )

            if proc.returncode != 0:
                error = f"sqlite3 exited with code {proc.returncode}: {proc.stderr.strip()}"
                exit_code = proc.returncode
            else:
                output_json = temp_copy_path / "output.json"
                if not output_json.is_file():
                    error = "output.json was not generated"
                    exit_code = 1
                else:
                    raw_text = output_json.read_text(encoding="utf-8").strip()
                    if not raw_text:
                        executed_count = 0
                        error = "Zero tests executed in output.json (empty output)"
                        exit_code = 1
                    else:
                        raw = json.loads(raw_text)
                        if not isinstance(raw, list):
                            error = "output.json is not a JSON list"
                            exit_code = 1
                        else:
                            tests = raw
                            executed_count = len(tests)
                            passed_count = sum(1 for item in tests if item.get("status") == "pass")
                            failed_count = executed_count - passed_count
                            if executed_count == 0:
                                error = "Zero tests executed in output.json"
                                exit_code = 1
                            elif failed_count > 0:
                                error = f"{failed_count} of {executed_count} test(s) failed"
                                exit_code = 1
                            else:
                                exit_code = 0
    finally:
        stub_after = sha256_file(solution_path)
        temp_cleaned = temp_copy_path is not None and not temp_copy_path.exists()
        if stub_before != stub_after:
            error = "Learner solution file hash changed during run!"
            exit_code = 1

    return RunResult(
        exit_code=exit_code,
        executed_count=executed_count,
        passed_count=passed_count,
        failed_count=failed_count,
        error=error,
        stub_sha256_before=stub_before,
        stub_sha256_after=stub_after,
        temp_dir_cleaned=temp_cleaned,
        tests=tests,
    )


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    default_exercise = repo_root / "exercises" / "practice" / "tournament"

    parser = argparse.ArgumentParser(description="Isolated runner for exercises/practice/tournament.")
    parser.add_argument(
        "--exercise-dir",
        type=Path,
        default=default_exercise,
        help="Path to the exercise directory (default: exercises/practice/tournament)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output structured JSON results",
    )
    args = parser.parse_args(argv)

    result = run_isolated_test(args.exercise_dir)
    if args.json:
        payload = {
            "exit_code": result.exit_code,
            "executed_count": result.executed_count,
            "passed_count": result.passed_count,
            "failed_count": result.failed_count,
            "error": result.error,
            "stub_sha256_before": result.stub_sha256_before,
            "stub_sha256_after": result.stub_sha256_after,
            "temp_dir_cleaned": result.temp_dir_cleaned,
        }
        print(json.dumps(payload, indent=2))
    else:
        status = "PASS" if result.exit_code == 0 else "FAIL"
        print(f"[{status}] tournament: {result.passed_count}/{result.executed_count} passed (temp_cleaned={result.temp_dir_cleaned})")
        if result.error:
            print(f"Error: {result.error}", file=sys.stderr)

    return result.exit_code


if __name__ == "__main__":
    sys.exit(main())
