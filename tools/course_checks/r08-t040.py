#!/usr/bin/env python3
"""Isolated test runner for exercises/practice/largest-series-product (R08-T040).

Runs the exercise's SQL test suite against the maintained reference
implementation without touching the learner files in the working tree:

1. Read the solution/test/example paths from .meta/config.json.
2. Copy the whole exercise directory (dotfiles included) into a temporary
   directory.
3. In that copy only, replace each solution file with the matching example
   file (or with --reference, to try another implementation).
4. Run ``sqlite3 -bail < <slug>_test.sql`` inside the copy.
5. Read output.json and require that every executed case has status "pass".
   The sqlite3 exit status alone is not enough: a wrong answer still exits 0.

Exit status:
    0  all executed cases passed
    1  at least one case did not pass (assertion failure)
    2  zero cases were executed
    3  sqlite3 failed, timed out, or produced no/invalid output.json
    4  usage or configuration error

The temporary copy is always removed, including after a failure, a timeout
or Ctrl-C.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SLUG = "largest-series-product"

EXIT_PASS = 0
EXIT_ASSERTION = 1
EXIT_ZERO_TESTS = 2
EXIT_CHILD = 3
EXIT_USAGE = 4

REPORTER_LINE = "-- Save results to ./output.json"


class RunnerError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def load_config(exercise_dir: Path) -> dict:
    config_path = exercise_dir / ".meta" / "config.json"
    try:
        files = json.loads(config_path.read_text())["files"]
        solution, test, example = files["solution"], files["test"], files["example"]
    except (OSError, KeyError, json.JSONDecodeError) as exc:
        raise RunnerError(EXIT_USAGE, f"cannot read {config_path}: {exc}") from exc
    if len(test) != 1:
        raise RunnerError(EXIT_USAGE, f"expected exactly one test file, got {test}")
    if len(solution) != len(example):
        raise RunnerError(EXIT_USAGE, "solution and example lists differ in length")
    return {"solution": solution, "test": test[0], "example": example}


def enabled_case_uuids(exercise_dir: Path) -> list[str]:
    """UUIDs in .meta/tests.toml that are not marked include = false."""
    with open(exercise_dir / ".meta" / "tests.toml", "rb") as fh:
        cases = tomllib.load(fh)
    return [uuid for uuid, case in cases.items() if case.get("include", True)]


def apply_selection(test_file: Path, only: list[str]) -> None:
    """Keep only the selected cases, in the temporary copy's test file."""
    text = test_file.read_text()
    if REPORTER_LINE not in text:
        raise RunnerError(EXIT_USAGE, f"{REPORTER_LINE!r} not found in {test_file.name}")
    quoted = ", ".join("'" + uuid.replace("'", "''") + "'" for uuid in only)
    delete = f"DELETE FROM tests WHERE uuid NOT IN ({quoted});\n"
    test_file.write_text(text.replace(REPORTER_LINE, delete + REPORTER_LINE, 1))


def run(
    slug: str = DEFAULT_SLUG,
    reference: list[Path] | None = None,
    only: list[str] | None = None,
    timeout: float = 120.0,
    tmp_root: Path | None = None,
) -> dict:
    exercise_dir = REPO_ROOT / "exercises" / "practice" / slug
    if not exercise_dir.is_dir():
        raise RunnerError(EXIT_USAGE, f"no such exercise: {exercise_dir}")
    config = load_config(exercise_dir)

    sources = reference or [exercise_dir / p for p in config["example"]]
    if len(sources) != len(config["solution"]):
        raise RunnerError(EXIT_USAGE, "need one reference file per solution file")

    with tempfile.TemporaryDirectory(prefix=f"r08-t040-{slug}-", dir=tmp_root) as tmp:
        copy = Path(tmp) / slug
        shutil.copytree(exercise_dir, copy)  # copies dotfiles (.meta, .docs) too
        for leftover in ("output.json", "user_output.md"):
            (copy / leftover).unlink(missing_ok=True)
        for src, dest in zip(sources, config["solution"]):
            shutil.copyfile(src, copy / dest)
        if only is not None:
            apply_selection(copy / config["test"], only)

        try:
            with open(copy / config["test"], "rb") as stdin:
                proc = subprocess.run(
                    ["sqlite3", "-bail"],
                    stdin=stdin,
                    cwd=copy,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )
        except subprocess.TimeoutExpired as exc:
            raise RunnerError(EXIT_CHILD, f"sqlite3 timed out after {timeout}s") from exc
        except FileNotFoundError as exc:
            raise RunnerError(EXIT_CHILD, "sqlite3 not found on PATH") from exc

        if proc.returncode != 0:
            raise RunnerError(
                EXIT_CHILD,
                f"sqlite3 exited with {proc.returncode}:\n{proc.stderr.strip()}",
            )
        output_path = copy / "output.json"
        if not output_path.exists():
            raise RunnerError(EXIT_CHILD, "sqlite3 did not write output.json")
        raw = output_path.read_text().strip()
        try:
            # sqlite3 writes nothing at all for an empty result set.
            results = json.loads(raw) if raw else []
        except json.JSONDecodeError as exc:
            raise RunnerError(EXIT_CHILD, f"invalid output.json: {exc}") from exc

    failed = [r for r in results if r.get("status") != "pass"]
    summary = {
        "slug": slug,
        "executed": len(results),
        "passed": len(results) - len(failed),
        "cases": [{"name": r.get("name", r.get("description")), "status": r.get("status")} for r in results],
        "failed": [{"name": r.get("name", r.get("description")), "message": r.get("message")} for r in failed],
        "enabled_in_tests_toml": len(enabled_case_uuids(exercise_dir)),
    }
    if not results:
        summary["exit"] = EXIT_ZERO_TESTS
    elif failed:
        summary["exit"] = EXIT_ASSERTION
    elif only is None and summary["executed"] != summary["enabled_in_tests_toml"]:
        # Every enabled case in tests.toml must have run; none silently dropped.
        summary["failed"].append(
            {
                "name": "(case count)",
                "message": f"ran {summary['executed']} cases but tests.toml "
                f"enables {summary['enabled_in_tests_toml']}",
            }
        )
        summary["exit"] = EXIT_ASSERTION
    else:
        summary["exit"] = EXIT_PASS
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--slug", default=DEFAULT_SLUG, help=argparse.SUPPRESS)
    parser.add_argument(
        "--reference",
        type=Path,
        action="append",
        help="implementation to test instead of .meta/example.sql",
    )
    parser.add_argument(
        "--only",
        nargs="*",
        metavar="UUID",
        help="run only these case UUIDs (no UUIDs = empty selection)",
    )
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--tmp-root", type=Path, help="parent directory for the temp copy")
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    args = parser.parse_args(argv)

    try:
        summary = run(args.slug, args.reference, args.only, args.timeout, args.tmp_root)
    except RunnerError as exc:
        summary = {"slug": args.slug, "exit": exc.code, "error": str(exc)}

    if args.json:
        print(json.dumps(summary, indent=2))
    elif "error" in summary:
        print(f"{args.slug}: ERROR: {summary['error']}", file=sys.stderr)
    else:
        print(f"{args.slug}: {summary['passed']}/{summary['executed']} cases passed")
        for failure in summary["failed"]:
            print(f"  FAIL {failure['name']}: {failure['message']}")
        if summary["exit"] == EXIT_ZERO_TESTS:
            print(f"{args.slug}: no cases were executed", file=sys.stderr)
    return summary["exit"]


if __name__ == "__main__":
    sys.exit(main())
