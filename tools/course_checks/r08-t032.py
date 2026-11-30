#!/usr/bin/env python3
"""Focused regeneration and round-trip check for exercises/practice/grains (R08-T032)."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def parse_tests_toml(tests_toml_path: Path) -> list[dict[str, Any]]:
    """Parse .meta/tests.toml entries without external dependencies (Python 3.9+ compatible)."""
    entries: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for raw_line in tests_toml_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        section_match = re.match(r"^\[([0-9a-fA-F-]+)\]$", line)
        if section_match:
            if current is not None:
                entries.append(current)
            current = {"uuid": section_match.group(1), "include": True}
            continue
        if current is None:
            continue
        kv_match = re.match(r"^([A-Za-z0-9_]+)\s*=\s*(.+)$", line)
        if kv_match:
            key, raw_val = kv_match.group(1), kv_match.group(2).strip()
            if raw_val == "true":
                val: Any = True
            elif raw_val == "false":
                val = False
            elif raw_val.startswith('"') and raw_val.endswith('"'):
                val = raw_val[1:-1]
            else:
                val = raw_val
            current[key] = val

    if current is not None:
        entries.append(current)
    return entries


def parse_grains_test_uuids(grains_test_path: Path) -> list[dict[str, str]]:
    """Extract (name, uuid, task, square, expected) tuples from grains_test.sql."""
    text = grains_test_path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"\(\s*'([^']+)'\s*,\s*'([0-9a-fA-F-]+)'\s*,\s*'([^']+)'\s*,\s*(\d+)\s*,\s*(\d+)\s*\)"
    )
    cases: list[dict[str, str]] = []
    for match in pattern.finditer(text):
        cases.append(
            {
                "name": match.group(1),
                "uuid": match.group(2),
                "task": match.group(3),
                "square": match.group(4),
                "expected": match.group(5),
            }
        )
    return cases


def check_generator_prerequisites() -> list[str]:
    """Return a list of missing prerequisites required by bin/generate_tests."""
    missing: list[str] = []
    if sys.version_info < (3, 12):
        missing.append(
            f"Python 3.12+ required by bin/generate_tests (PEP 701 f-strings, tomllib, datetime.UTC); found {sys.version.split()[0]}"
        )
    if importlib.util.find_spec("jinja2") is None:
        missing.append("Python package 'jinja2' is not installed")
    cache_dir = os.getenv("XDG_CACHE_HOME", os.path.expanduser("~/.cache"))
    specs_dir = Path(cache_dir) / "exercism" / "configlet" / "problem-specifications"
    if not specs_dir.is_dir():
        missing.append(f"problem-specifications cache not found at {specs_dir}")
    return missing


def run_generator_in_temp_repo(repo_root: Path, exercise_dir: Path, prefix: str) -> tuple[dict[str, Any], str, str]:
    """Copy bin/ and exercises/practice/grains (with dotfiles) into a temp repo and invoke bin/generate_tests grains."""
    with tempfile.TemporaryDirectory(prefix=prefix) as tmp_dir:
        temp_repo = Path(tmp_dir) / "repo"
        temp_repo.mkdir()
        shutil.copytree(repo_root / "bin", temp_repo / "bin")
        temp_exercise = temp_repo / "exercises" / "practice" / "grains"
        shutil.copytree(exercise_dir, temp_exercise)

        cmd = [sys.executable, "bin/generate_tests", "grains"]
        proc = subprocess.run(cmd, cwd=temp_repo, capture_output=True, text=True)

        grains_test_text = (temp_exercise / "grains_test.sql").read_text(encoding="utf-8")
        data_csv_text = (temp_exercise / "data.csv").read_text(encoding="utf-8")

        exec_record = {
            "command": " ".join(cmd),
            "cwd_type": "isolated_temp_repo",
            "exit_code": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
        }
        return exec_record, grains_test_text, data_csv_text


def compare_two_temp_copies(repo_root: Path, exercise_dir: Path) -> dict[str, Any]:
    """Create two fresh temp copies, invoke bin/generate_tests grains in each when prerequisites exist, and compare outputs."""
    missing_prereqs = check_generator_prerequisites()

    if missing_prereqs:
        return {
            "generator_command": "bin/generate_tests grains",
            "generator_status": "skipped",
            "skip_reason": "; ".join(missing_prereqs),
            "failure_reason": None,
            "missing_prerequisites": missing_prereqs,
            "reproducibility_verified": False,
            "copy_a_execution": None,
            "copy_b_execution": None,
            "template_create_test_table_exists": (exercise_dir / ".meta" / "template.create_test_table.j2").exists(),
            "template_data_exists": (exercise_dir / ".meta" / "template.data.j2").exists(),
            "comparison": None,
        }

    exec_a, test_a, csv_a = run_generator_in_temp_repo(repo_root, exercise_dir, "grains_gen_a_")
    exec_b, test_b, csv_b = run_generator_in_temp_repo(repo_root, exercise_dir, "grains_gen_b_")
    ran_both = exec_a["exit_code"] == 0 and exec_b["exit_code"] == 0

    if not ran_both:
        return {
            "generator_command": "bin/generate_tests grains",
            "generator_status": "failed",
            "skip_reason": None,
            "failure_reason": (
                f"bin/generate_tests exited non-zero "
                f"(copy_a={exec_a['exit_code']}, copy_b={exec_b['exit_code']})"
            ),
            "missing_prerequisites": [],
            "reproducibility_verified": False,
            "copy_a_execution": exec_a,
            "copy_b_execution": exec_b,
            "template_create_test_table_exists": (exercise_dir / ".meta" / "template.create_test_table.j2").exists(),
            "template_data_exists": (exercise_dir / ".meta" / "template.data.j2").exists(),
            "comparison": None,
        }

    source_test = (exercise_dir / "grains_test.sql").read_text(encoding="utf-8")
    source_csv = (exercise_dir / "data.csv").read_text(encoding="utf-8")

    csv_matches_copies = csv_a == csv_b
    csv_matches_source = csv_a == source_csv
    # Only data.csv is generated by bin/generate_tests grains; grains_test.sql is hand-maintained.
    reproducibility_verified = csv_matches_copies and csv_matches_source
    grains_test_untouched = (test_a == test_b) and (test_a == source_test)

    return {
        "generator_command": "bin/generate_tests grains",
        "generator_status": "ran",
        "skip_reason": None,
        "failure_reason": None,
        "missing_prerequisites": [],
        "reproducibility_verified": reproducibility_verified,
        "copy_a_execution": exec_a,
        "copy_b_execution": exec_b,
        "template_create_test_table_exists": (exercise_dir / ".meta" / "template.create_test_table.j2").exists(),
        "template_data_exists": (exercise_dir / ".meta" / "template.data.j2").exists(),
        "comparison": {
            "generated_file": "data.csv",
            "data_csv_matches_between_copies": csv_matches_copies,
            "data_csv_matches_source": csv_matches_source,
            "hand_maintained_test_file": "grains_test.sql",
            "grains_test_untouched_by_generator": grains_test_untouched,
        },
    }


def run_check(repo_root: Path, exercise_dir: Path) -> dict[str, Any]:
    exercise_root = exercise_dir.resolve()
    toml_entries = parse_tests_toml(exercise_root / ".meta" / "tests.toml")
    enabled_entries = [e for e in toml_entries if e.get("include", True)]
    excluded_entries = [e for e in toml_entries if not e.get("include", True)]

    reimplemented_uuids = {e["reimplements"] for e in enabled_entries if "reimplements" in e}
    expected_enabled_uuids = [e["uuid"] for e in enabled_entries if e["uuid"] not in reimplemented_uuids]

    test_cases = parse_grains_test_uuids(exercise_root / "grains_test.sql")
    actual_uuids = [c["uuid"] for c in test_cases]
    uuids_match = actual_uuids == expected_enabled_uuids

    manifest_validation_ok = len(actual_uuids) > 0 and uuids_match
    regen = compare_two_temp_copies(repo_root, exercise_root)
    reproducibility_verified = bool(regen["reproducibility_verified"])

    return {
        "ok": manifest_validation_ok and reproducibility_verified,
        "manifest_validation_ok": manifest_validation_ok,
        "reproducibility_verified": reproducibility_verified,
        "tests_toml_total": len(toml_entries),
        "tests_toml_enabled": len(expected_enabled_uuids),
        "tests_toml_excluded": len(excluded_entries),
        "grains_test_cases": len(actual_uuids),
        "uuids_match_exactly": uuids_match,
        "expected_enabled_uuids": expected_enabled_uuids,
        "actual_uuids": actual_uuids,
        "generator_reproducibility": regen,
    }


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    default_exercise = repo_root / "exercises" / "practice" / "grains"

    parser = argparse.ArgumentParser(description="Focused regeneration check for exercises/practice/grains.")
    parser.add_argument(
        "--exercise-dir",
        type=Path,
        default=default_exercise,
        help="Path to the grains exercise directory",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output structured JSON report",
    )
    args = parser.parse_args(argv)

    report = run_check(repo_root, args.exercise_dir)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        manifest_status = "PASS" if report["manifest_validation_ok"] else "FAIL"
        gen = report["generator_reproducibility"]
        repro_status = "PASS" if report["reproducibility_verified"] else "NOT VERIFIED"
        print(
            f"Manifest validation: {manifest_status} "
            f"({report['grains_test_cases']}/{report['tests_toml_enabled']} enabled cases matched, "
            f"{report['tests_toml_excluded']} excluded)"
        )
        print(
            f"Generator reproducibility: {repro_status} "
            f"(generator_status={gen['generator_status']})"
        )
        if gen.get("skip_reason"):
            print(f"Skip reason: {gen['skip_reason']}")

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
