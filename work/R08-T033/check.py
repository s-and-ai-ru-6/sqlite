#!/usr/bin/env python3
"""Mutation-driven regression check for R08-T033 (exercises/practice/flatten-array)."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


REJECTING_UUID = "0705a8e5-dc86-4cec-8909-150c5e54fa9c"
REJECTING_DESCRIPTION = "null values are omitted from the final result"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def get_tool_version(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Tool check failed for {' '.join(cmd)}: {proc.stderr.strip()}")
    return proc.stdout.strip()


def parse_tests_toml_descriptions(tests_toml: Path) -> list[str]:
    """Extract enabled test descriptions from .meta/tests.toml (excluding include = false)."""
    descriptions: list[str] = []
    current_desc: str | None = None
    included = True

    for raw_line in tests_toml.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^\[[0-9a-fA-F-]+\]$", line):
            if current_desc is not None and included:
                descriptions.append(current_desc)
            current_desc = None
            included = True
            continue
        desc_match = re.match(r'^description\s*=\s*"(.*)"\s*$', line)
        if desc_match:
            current_desc = desc_match.group(1)
        elif re.match(r"^include\s*=\s*false\s*$", line):
            included = False

    if current_desc is not None and included:
        descriptions.append(current_desc)
    return descriptions


def make_mutant_sql(example_sql: str) -> str:
    """Create a deliberate mutant by removing the null-exclusion predicate."""
    mutated, count = re.subn(r"\s+AND\s+j\.value\s+NOTNULL\b", "", example_sql)
    if count != 1:
        raise RuntimeError(f"Expected 1 occurrence of 'AND j.value NOTNULL' in example.sql, found {count}")
    return mutated


def run_in_temp_copy(
    exercise_dir: Path,
    solution_rel: Path,
    test_rel: Path,
    solution_sql: str,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="flatten_array_r08_t033_") as tmp_dir:
        temp_exercise = Path(tmp_dir) / "flatten-array"
        shutil.copytree(exercise_dir, temp_exercise)

        assert (temp_exercise / ".meta" / "config.json").is_file(), "Dotfile .meta/config.json missing in temp copy"
        assert (temp_exercise / ".docs" / "instructions.md").is_file(), "Dotfile .docs/instructions.md missing in temp copy"

        (temp_exercise / solution_rel).write_text(solution_sql, encoding="utf-8")

        with (temp_exercise / test_rel).open("r", encoding="utf-8") as test_fh:
            proc = subprocess.run(
                ["sqlite3", "-bail"],
                stdin=test_fh,
                cwd=temp_exercise,
                capture_output=True,
                text=True,
            )

        if proc.returncode != 0:
            return {
                "returncode": proc.returncode,
                "error": f"sqlite3 exited with {proc.returncode}: {proc.stderr.strip()}",
                "executed_count": 0,
                "tests": [],
            }

        output_json = temp_exercise / "output.json"
        if not output_json.is_file():
            return {
                "returncode": 1,
                "error": "output.json was not generated",
                "executed_count": 0,
                "tests": [],
            }

        raw_text = output_json.read_text(encoding="utf-8").strip()
        if not raw_text:
            return {
                "returncode": 1,
                "error": "Zero tests executed (empty output.json)",
                "executed_count": 0,
                "tests": [],
            }

        results: list[dict[str, Any]] = json.loads(raw_text)
        return {
            "returncode": proc.returncode,
            "error": None,
            "executed_count": len(results),
            "tests": results,
        }


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    exercise_dir = repo_root / "exercises" / "practice" / "flatten-array"
    evidence_path = Path(__file__).resolve().parent / "evidence.json"

    tool_versions = {
        "python3": get_tool_version([sys.executable, "--version"]),
        "sqlite3": get_tool_version(["sqlite3", "--version"]),
        "jq": get_tool_version(["jq", "--version"]),
    }

    config_data = json.loads((exercise_dir / ".meta" / "config.json").read_text(encoding="utf-8"))
    files_obj = config_data["files"]
    solution_rel = Path(files_obj["solution"][0])
    test_rel = Path(files_obj["test"][0])
    example_rel = Path(files_obj["example"][0])

    orig_stub = exercise_dir / solution_rel
    stub_hash_before = sha256_file(orig_stub)
    expected_descriptions = parse_tests_toml_descriptions(exercise_dir / ".meta" / "tests.toml")

    example_sql = (exercise_dir / example_rel).read_text(encoding="utf-8")
    mutant_sql = make_mutant_sql(example_sql)

    # 1. Run original reference
    orig_run = run_in_temp_copy(exercise_dir, solution_rel, test_rel, example_sql)
    orig_passed = [t for t in orig_run["tests"] if t.get("status") == "pass"]
    orig_failed = [t for t in orig_run["tests"] if t.get("status") != "pass"]
    orig_ok = (
        orig_run["returncode"] == 0
        and orig_run["error"] is None
        and orig_run["executed_count"] > 0
        and orig_run["executed_count"] == len(expected_descriptions)
        and len(orig_failed) == 0
        and [t.get("description") for t in orig_run["tests"]] == expected_descriptions
    )

    # 2. Run deliberate mutant
    mutant_run = run_in_temp_copy(exercise_dir, solution_rel, test_rel, mutant_sql)
    mutant_passed = [t for t in mutant_run["tests"] if t.get("status") == "pass"]
    mutant_failed = [t for t in mutant_run["tests"] if t.get("status") != "pass"]
    rejecting_matches = [t for t in mutant_run["tests"] if t.get("description") == REJECTING_DESCRIPTION]
    mutant_rejected_target = (
        len(rejecting_matches) == 1 and rejecting_matches[0].get("status") == "fail"
    )
    mutant_ok = (
        mutant_run["returncode"] == 0
        and mutant_run["executed_count"] == len(expected_descriptions)
        and mutant_rejected_target
    )

    stub_hash_after = sha256_file(orig_stub)
    stub_unchanged = stub_hash_before == stub_hash_after

    evidence = {
        "task": "R08-T033",
        "exercise": "exercises/practice/flatten-array",
        "tool_versions": tool_versions,
        "inputs": {
            "config_files": files_obj,
            "tests_toml_enabled_count": len(expected_descriptions),
            "command": "sqlite3 -bail < flatten-array_test.sql",
            "mutant_change": "Removed 'AND j.value NOTNULL' from WHERE clause in .meta/example.sql",
            "rejecting_case": {
                "uuid": REJECTING_UUID,
                "description": REJECTING_DESCRIPTION,
                "input_array": "[1,2,null]",
                "expected": "[1,2]",
            },
        },
        "original_reference_run": {
            "expected": {"returncode": 0, "executed_count": len(expected_descriptions), "all_status": "pass"},
            "actual": {
                "returncode": orig_run["returncode"],
                "executed_count": orig_run["executed_count"],
                "passed_count": len(orig_passed),
                "failed_count": len(orig_failed),
                "all_passed": orig_ok,
            },
            "passed_expectation": orig_ok,
        },
        "mutant_run": {
            "expected": {
                "returncode": 0,
                "executed_count": len(expected_descriptions),
                "rejecting_case_status": "fail",
            },
            "actual": {
                "returncode": mutant_run["returncode"],
                "executed_count": mutant_run["executed_count"],
                "passed_count": len(mutant_passed),
                "failed_count": len(mutant_failed),
                "rejecting_case_status": rejecting_matches[0].get("status") if rejecting_matches else None,
                "rejecting_case_message": rejecting_matches[0].get("message") if rejecting_matches else None,
                "failed_descriptions": [t.get("description") for t in mutant_failed],
            },
            "passed_expectation": mutant_ok,
        },
        "learner_stub_unchanged": {
            "path": str(solution_rel),
            "sha256_before": stub_hash_before,
            "sha256_after": stub_hash_after,
            "unchanged": stub_unchanged,
        },
    }
    evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    print(f"Original reference run: {'PASS' if orig_ok else 'FAIL'} ({len(orig_passed)}/{orig_run['executed_count']} passed)")
    print(
        f"Mutant run: {'PASS' if mutant_ok else 'FAIL'} "
        f"({len(mutant_passed)} passed, {len(mutant_failed)} failed; "
        f"rejecting case '{REJECTING_DESCRIPTION}' status={rejecting_matches[0].get('status') if rejecting_matches else None})"
    )
    print(f"Learner stub unchanged: {orig_stub.relative_to(repo_root)} (sha256={stub_hash_after[:12]}...)")
    print(f"Evidence saved to: {evidence_path.relative_to(repo_root)}")

    return 0 if (orig_ok and mutant_ok and stub_unchanged) else 1


if __name__ == "__main__":
    sys.exit(main())
