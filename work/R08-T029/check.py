#!/usr/bin/env python3
"""Verification script for R08-T029 (exercises/practice/tournament)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path


def get_tool_version(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Tool check failed for {' '.join(cmd)}: {proc.stderr.strip()}")
    return proc.stdout.strip()


def parse_tests_toml_descriptions(tests_toml: Path) -> list[str]:
    descriptions: list[str] = []
    for line in tests_toml.read_text(encoding="utf-8").splitlines():
        match = re.match(r'^description\s*=\s*"(.*)"\s*$', line.strip())
        if match:
            descriptions.append(match.group(1))
    return descriptions


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(repo_root / "tools" / "course_checks"))
    r08_t029 = __import__("r08-t029")

    exercise_dir = repo_root / "exercises" / "practice" / "tournament"
    evidence_path = Path(__file__).resolve().parent / "evidence.json"

    tool_versions = {
        "python3": get_tool_version([sys.executable, "--version"]),
        "sqlite3": get_tool_version(["sqlite3", "--version"]),
        "jq": get_tool_version(["jq", "--version"]),
    }

    config_data = json.loads((exercise_dir / ".meta" / "config.json").read_text(encoding="utf-8"))
    expected_descriptions = parse_tests_toml_descriptions(exercise_dir / ".meta" / "tests.toml")

    # 1. Real reference run (must pass all 12 cases)
    real_res = r08_t029.run_isolated_test(exercise_dir)
    real_ok = (
        real_res.exit_code == 0
        and real_res.executed_count == len(expected_descriptions)
        and real_res.passed_count == len(expected_descriptions)
        and real_res.failed_count == 0
        and [t.get("description") for t in real_res.tests] == expected_descriptions
        and real_res.stub_sha256_before == real_res.stub_sha256_after
        and real_res.temp_dir_cleaned
    )

    # 2. Deliberately failing reference run (must exit non-zero and preserve stub hash)
    failing_sql = "UPDATE tournament SET result = 'DELIBERATELY_WRONG';\n"
    fail_res = r08_t029.run_isolated_test(exercise_dir, override_solution_sql=failing_sql)
    fail_ok = (
        fail_res.exit_code != 0
        and fail_res.executed_count == len(expected_descriptions)
        and fail_res.failed_count > 0
        and fail_res.stub_sha256_before == fail_res.stub_sha256_after
        and fail_res.temp_dir_cleaned
    )

    # 3. Empty test selection run (must exit non-zero on zero tests and preserve stub hash)
    empty_res = r08_t029.run_isolated_test(exercise_dir, empty_tests=True)
    empty_ok = (
        empty_res.exit_code != 0
        and empty_res.executed_count == 0
        and empty_res.stub_sha256_before == empty_res.stub_sha256_after
        and empty_res.temp_dir_cleaned
    )

    # 4. Also verify CLI invocation of tools/course_checks/r08-t029.py
    cli_proc = subprocess.run(
        [sys.executable, str(repo_root / "tools" / "course_checks" / "r08-t029.py"), "--json"],
        capture_output=True,
        text=True,
    )
    cli_ok = cli_proc.returncode == 0

    evidence = {
        "task": "R08-T029",
        "exercise": "exercises/practice/tournament",
        "tool_versions": tool_versions,
        "inputs": {
            "config_files": config_data["files"],
            "tests_toml_count": len(expected_descriptions),
            "command": "sqlite3 -bail < tournament_test.sql",
        },
        "runs": {
            "real_reference": {
                "expected": {"exit_code": 0, "executed_count": len(expected_descriptions), "all_pass": True},
                "actual": {
                    "exit_code": real_res.exit_code,
                    "executed_count": real_res.executed_count,
                    "passed_count": real_res.passed_count,
                    "failed_count": real_res.failed_count,
                    "stub_sha256_before": real_res.stub_sha256_before,
                    "stub_sha256_after": real_res.stub_sha256_after,
                    "hashes_identical": real_res.stub_sha256_before == real_res.stub_sha256_after,
                    "temp_dir_cleaned": real_res.temp_dir_cleaned,
                },
                "passed_expectation": real_ok,
            },
            "deliberately_failing_reference": {
                "expected": {"exit_code_nonzero": True, "failed_count_gt_0": True},
                "actual": {
                    "exit_code": fail_res.exit_code,
                    "executed_count": fail_res.executed_count,
                    "passed_count": fail_res.passed_count,
                    "failed_count": fail_res.failed_count,
                    "error": fail_res.error,
                    "stub_sha256_before": fail_res.stub_sha256_before,
                    "stub_sha256_after": fail_res.stub_sha256_after,
                    "hashes_identical": fail_res.stub_sha256_before == fail_res.stub_sha256_after,
                    "temp_dir_cleaned": fail_res.temp_dir_cleaned,
                },
                "passed_expectation": fail_ok,
            },
            "empty_test_selection": {
                "expected": {"exit_code_nonzero": True, "executed_count": 0},
                "actual": {
                    "exit_code": empty_res.exit_code,
                    "executed_count": empty_res.executed_count,
                    "error": empty_res.error,
                    "stub_sha256_before": empty_res.stub_sha256_before,
                    "stub_sha256_after": empty_res.stub_sha256_after,
                    "hashes_identical": empty_res.stub_sha256_before == empty_res.stub_sha256_after,
                    "temp_dir_cleaned": empty_res.temp_dir_cleaned,
                },
                "passed_expectation": empty_ok,
            },
            "runner_cli": {
                "expected": {"exit_code": 0},
                "actual": {"exit_code": cli_proc.returncode},
                "passed_expectation": cli_ok,
            },
        },
    }
    evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    print(f"Real reference run: {'PASS' if real_ok else 'FAIL'} ({real_res.passed_count}/{real_res.executed_count} passed)")
    print(f"Failing reference run: {'PASS' if fail_ok else 'FAIL'} (exit={fail_res.exit_code}, failed={fail_res.failed_count})")
    print(f"Empty test selection run: {'PASS' if empty_ok else 'FAIL'} (exit={empty_res.exit_code}, executed={empty_res.executed_count})")
    print(f"Runner CLI check: {'PASS' if cli_ok else 'FAIL'} (exit={cli_proc.returncode})")
    print(f"Learner stub hash identical across all runs: {real_res.stub_sha256_before[:12]}...")
    print(f"Evidence saved to: {evidence_path.relative_to(repo_root)}")

    return 0 if (real_ok and fail_ok and empty_ok and cli_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
