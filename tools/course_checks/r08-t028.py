#!/usr/bin/env python3
"""Path and metadata configuration checker for exercises/practice/wordy (R08-T028)."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any


class MetadataValidationError(ValueError):
    """Raised when exercise metadata fails path or schema validation."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


def load_config(exercise_dir: Path) -> dict[str, Any]:
    """Load .meta/config.json from the given exercise directory."""
    config_path = exercise_dir / ".meta" / "config.json"
    if not config_path.is_file():
        raise MetadataValidationError("missing-config", f"Missing config file: {config_path}")
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise MetadataValidationError("invalid-json", f"Invalid JSON in {config_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise MetadataValidationError("invalid-config", f"Expected JSON object in {config_path}")
    return data


def resolve_exercise_path(exercise_root: Path, role: str, rel_path: Any) -> Path:
    """Resolve a declared relative path inside exercise_root, rejecting traversal and missing files."""
    if not isinstance(rel_path, str) or not rel_path.strip():
        raise MetadataValidationError(
            f"invalid-path-{role}",
            f"Invalid empty/non-string path for '{role}': {rel_path!r}",
        )

    candidate = Path(rel_path)
    if candidate.is_absolute():
        raise MetadataValidationError(
            "outside-exercise",
            f"Absolute path is not allowed for '{role}': {rel_path}",
        )

    if ".." in candidate.parts:
        raise MetadataValidationError(
            "outside-exercise",
            f"Parent traversal ('..') is not allowed for '{role}': {rel_path}",
        )

    resolved = (exercise_root / candidate).resolve()
    try:
        resolved.relative_to(exercise_root)
    except ValueError as exc:
        raise MetadataValidationError(
            "outside-exercise",
            f"Resolved path escapes exercise directory for '{role}': {rel_path} -> {resolved}",
        ) from exc

    if not resolved.is_file():
        missing_reason = {
            "example": "missing-reference",
            "exemplar": "missing-reference",
            "test": "missing-test",
            "solution": "missing-solution",
        }.get(role, f"missing-{role}")
        raise MetadataValidationError(
            missing_reason,
            f"Declared file for '{role}' does not exist: {rel_path} (resolved: {resolved})",
        )

    return resolved


def validate_exercise_metadata(
    exercise_dir: Path, config_data: dict[str, Any] | None = None
) -> dict[str, list[Path]]:
    """Parse and validate all paths in the metadata 'files' object."""
    exercise_root = exercise_dir.resolve()
    if not exercise_root.is_dir():
        raise MetadataValidationError("missing-exercise-dir", f"Exercise directory not found: {exercise_root}")

    data = load_config(exercise_root) if config_data is None else config_data
    files_obj = data.get("files")
    if not isinstance(files_obj, dict) or not files_obj:
        raise MetadataValidationError("missing-files", "Metadata 'files' must be a non-empty object")

    for required_role in ("solution", "test"):
        if not files_obj.get(required_role):
            raise MetadataValidationError(
                f"missing-{required_role}-entry",
                f"Metadata 'files' must declare a non-empty '{required_role}' list",
            )

    if not (files_obj.get("example") or files_obj.get("exemplar")):
        raise MetadataValidationError(
            "missing-reference-entry",
            "Metadata 'files' must declare a non-empty 'example' or 'exemplar' list",
        )

    resolved_files: dict[str, list[Path]] = {}
    for role, paths in files_obj.items():
        if not isinstance(paths, list) or not paths:
            raise MetadataValidationError(
                f"invalid-role-{role}",
                f"Metadata 'files.{role}' must be a non-empty list",
            )
        resolved_files[role] = [resolve_exercise_path(exercise_root, role, p) for p in paths]

    return resolved_files


def run_fixture_checks(exercise_dir: Path) -> list[dict[str, Any]]:
    """Validate the real config.json and verify three invalid fixtures fail for intended reasons."""
    real_config = load_config(exercise_dir)
    results: list[dict[str, Any]] = []

    # 1. Real metadata must pass
    try:
        resolved = validate_exercise_metadata(exercise_dir, real_config)
        results.append(
            {
                "name": "real-config",
                "expected": "pass",
                "actual": "pass",
                "expected_reason": None,
                "actual_reason": None,
                "resolved_files": {
                    role: [str(p.relative_to(exercise_dir.resolve())) for p in paths]
                    for role, paths in resolved.items()
                },
                "passed_expectation": True,
            }
        )
    except MetadataValidationError as exc:
        results.append(
            {
                "name": "real-config",
                "expected": "pass",
                "actual": "fail",
                "expected_reason": None,
                "actual_reason": exc.reason,
                "message": str(exc),
                "passed_expectation": False,
            }
        )

    # 2. Three deliberately invalid metadata fixtures
    invalid_fixtures = [
        (
            "missing-reference",
            {"example": [".meta/nonexistent_example.sql"]},
            "missing-reference",
        ),
        (
            "missing-test",
            {"test": ["nonexistent_wordy_test.sql"]},
            "missing-test",
        ),
        (
            "outside-exercise",
            {"solution": ["../two-fer/two-fer.sql"]},
            "outside-exercise",
        ),
    ]

    for name, files_patch, expected_reason in invalid_fixtures:
        fixture_config = copy.deepcopy(real_config)
        fixture_config["files"].update(files_patch)
        try:
            validate_exercise_metadata(exercise_dir, fixture_config)
            results.append(
                {
                    "name": name,
                    "expected": "fail",
                    "actual": "pass",
                    "expected_reason": expected_reason,
                    "actual_reason": None,
                    "message": "Unexpectedly passed validation",
                    "passed_expectation": False,
                }
            )
        except MetadataValidationError as exc:
            results.append(
                {
                    "name": name,
                    "expected": "fail",
                    "actual": "fail",
                    "expected_reason": expected_reason,
                    "actual_reason": exc.reason,
                    "message": str(exc),
                    "passed_expectation": exc.reason == expected_reason,
                }
            )

    return results


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    default_exercise = repo_root / "exercises" / "practice" / "wordy"

    parser = argparse.ArgumentParser(description="Validate exercise metadata file paths.")
    parser.add_argument(
        "--exercise-dir",
        type=Path,
        default=default_exercise,
        help="Path to the exercise directory (default: exercises/practice/wordy)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output structured JSON results",
    )
    args = parser.parse_args(argv)

    results = run_fixture_checks(args.exercise_dir)
    all_ok = all(item["passed_expectation"] for item in results)

    if args.json:
        print(json.dumps({"ok": all_ok, "results": results}, indent=2))
    else:
        for item in results:
            status = "OK" if item["passed_expectation"] else "FAIL"
            detail = item.get("message", "all declared files resolved")
            print(f"[{status}] {item['name']}: expected={item['expected']}, actual={item['actual']} ({detail})")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
