#!/usr/bin/env python3
"""Automated isolated verification script for R08-T032 (exercises/practice/grains)."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def get_tool_version(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Tool check failed for {' '.join(cmd)}: {proc.stderr.strip()}")
    return proc.stdout.strip()


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    exercise_dir = repo_root / "exercises" / "practice" / "grains"
    regen_checker = repo_root / "tools" / "course_checks" / "r08-t032.py"
    evidence_path = Path(__file__).resolve().parent / "evidence.json"

    tool_versions = {
        "python3": get_tool_version([sys.executable, "--version"]),
        "sqlite3": get_tool_version(["sqlite3", "--version"]),
        "jq": get_tool_version(["jq", "--version"]),
    }

    # 1. Run focused regeneration & manifest check (always parse JSON even if generator skipped)
    regen_proc = subprocess.run(
        [sys.executable, str(regen_checker), "--exercise-dir", str(exercise_dir), "--json"],
        capture_output=True,
        text=True,
    )
    if not regen_proc.stdout.strip():
        print(f"Regeneration check produced no output (exit={regen_proc.returncode}): {regen_proc.stderr}", file=sys.stderr)
        return 1

    regen_report = json.loads(regen_proc.stdout)
    manifest_ok = bool(regen_report.get("manifest_validation_ok"))
    reproducibility_verified = bool(regen_report.get("reproducibility_verified"))

    # 2. Resolve paths from .meta/config.json
    config_data = json.loads((exercise_dir / ".meta" / "config.json").read_text(encoding="utf-8"))
    files_obj = config_data["files"]
    solution_rel = Path(files_obj["solution"][0])
    test_rel = Path(files_obj["test"][0])
    example_rel = Path(files_obj["example"][0])

    orig_stub = exercise_dir / solution_rel
    orig_test = exercise_dir / test_rel
    stub_hash_before = sha256_file(orig_stub)
    test_hash_before = sha256_file(orig_test)

    # 3. Copy exercise (including dotfiles) into temporary directory and run SQLite tests
    sqlite_ok = False
    executed_count = 0
    failing: list[dict[str, Any]] = []
    test_results: list[dict[str, Any]] = []
    sqlite_returncode = 1

    with tempfile.TemporaryDirectory(prefix="grains_r08_t032_") as tmp_dir:
        temp_exercise = Path(tmp_dir) / "grains"
        shutil.copytree(exercise_dir, temp_exercise)

        assert (temp_exercise / ".meta" / "config.json").is_file(), "Dotfile .meta/config.json missing in temp copy"
        assert (temp_exercise / ".docs" / "instructions.md").is_file(), "Dotfile .docs/instructions.md missing in temp copy"

        temp_solution = temp_exercise / solution_rel
        temp_example = temp_exercise / example_rel
        temp_test = temp_exercise / test_rel

        shutil.copyfile(temp_example, temp_solution)

        with temp_test.open("r", encoding="utf-8") as test_fh:
            sqlite_proc = subprocess.run(
                ["sqlite3", "-bail"],
                stdin=test_fh,
                cwd=temp_exercise,
                capture_output=True,
                text=True,
            )

        sqlite_returncode = sqlite_proc.returncode
        if sqlite_returncode == 0:
            output_json_path = temp_exercise / "output.json"
            if output_json_path.is_file():
                raw_text = output_json_path.read_text(encoding="utf-8").strip()
                if raw_text:
                    test_results = json.loads(raw_text)
                    executed_count = len(test_results)
                    failing = [entry for entry in test_results if entry.get("status") != "pass"]
                    sqlite_ok = (
                        executed_count > 0
                        and len(failing) == 0
                        and executed_count == regen_report["tests_toml_enabled"]
                    )

    stub_hash_after = sha256_file(orig_stub)
    test_hash_after = sha256_file(orig_test)
    hashes_ok = (stub_hash_before == stub_hash_after) and (test_hash_before == test_hash_after)
    passed_count = executed_count - len(failing)

    evidence = {
        "task": "R08-T032",
        "exercise": "exercises/practice/grains",
        "tool_versions": tool_versions,
        "inputs": {
            "config_files": files_obj,
            "generation_command": "bin/generate_tests grains",
            "test_command": "sqlite3 -bail < grains_test.sql",
        },
        "manifest_validation": {
            "status": "pass" if manifest_ok else "fail",
            "tests_toml_total": regen_report["tests_toml_total"],
            "tests_toml_enabled": regen_report["tests_toml_enabled"],
            "tests_toml_excluded": regen_report["tests_toml_excluded"],
            "grains_test_cases": regen_report["grains_test_cases"],
            "uuids_match_exactly": regen_report["uuids_match_exactly"],
            "expected_enabled_uuids": regen_report["expected_enabled_uuids"],
            "actual_uuids": regen_report["actual_uuids"],
        },
        "generator_reproducibility": regen_report["generator_reproducibility"],
        "reference_sqlite_tests": {
            "status": "pass" if sqlite_ok else "fail",
            "expected": {
                "returncode": 0,
                "min_tests": 1,
                "expected_count": regen_report["tests_toml_enabled"],
                "all_status": "pass",
            },
            "actual": {
                "returncode": sqlite_returncode,
                "executed_count": executed_count,
                "passed_count": passed_count,
                "failed_count": len(failing),
                "all_passed": sqlite_ok,
                "tests": [
                    {"name": entry["name"], "status": entry["status"]}
                    for entry in test_results
                ],
            },
        },
        "working_tree_integrity": {
            "learner_stub_path": str(solution_rel),
            "learner_stub_unchanged": stub_hash_before == stub_hash_after,
            "learner_stub_sha256": stub_hash_after,
            "test_file_path": str(test_rel),
            "test_file_unchanged": test_hash_before == test_hash_after,
            "test_file_sha256": test_hash_after,
        },
    }
    evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    gen_info = regen_report["generator_reproducibility"]
    print(
        f"Manifest validation: {'PASS' if manifest_ok else 'FAIL'} "
        f"({regen_report['grains_test_cases']}/{regen_report['tests_toml_enabled']} enabled cases, "
        f"{regen_report['tests_toml_excluded']} excluded)"
    )
    print(f"Reference SQLite tests: {'PASS' if sqlite_ok else 'FAIL'} ({passed_count}/{executed_count} cases passed)")
    print(
        f"Generator reproducibility: {'PASS' if reproducibility_verified else 'NOT VERIFIED'} "
        f"(generator_status={gen_info['generator_status']})"
    )
    if gen_info.get("skip_reason"):
        print(f"Generator skip reason: {gen_info['skip_reason']}")
    print(f"Learner stub unchanged: {orig_stub.relative_to(repo_root)} (sha256={stub_hash_after[:12]}...)")
    print(f"Evidence saved to: {evidence_path.relative_to(repo_root)}")

    overall_ok = manifest_ok and sqlite_ok and reproducibility_verified and hashes_ok
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
