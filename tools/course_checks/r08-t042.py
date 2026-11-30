#!/usr/bin/env python3
"""Regeneration and reference check for exercises/practice/acronym (R08-T042).

Two checks, both run by default:

regen
    Copies bin/generate_tests and the acronym exercise into two fresh
    temporary trees and runs ``bin/generate_tests acronym`` in each. The
    generated files (create_test_table.sql and data.csv) must be the same in
    both runs and the same as the committed files. Lines starting with
    "# generated on " are ignored, because the generator puts a timestamp
    there; acronym's templates do not print that header, so in practice
    nothing is ignored. Every case that tests.toml enables (minus the ones
    replaced by a "reimplements" case) must appear in the generated table.

test
    Copies the exercise to a temporary directory, puts .meta/example.sql in
    place of acronym.sql in that copy only, runs
    ``sqlite3 -bail < acronym_test.sql`` and requires every entry in
    output.json to have status "pass".

Exit status:
    0  everything passed
    1  assertion failure (a case failed, generated output differs, or a case
       is missing)
    2  zero test cases were executed
    3  a child process (generator or sqlite3) failed or timed out
    4  usage or configuration error

The working tree is never written to; temporary trees are always removed.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SLUG = "acronym"
GENERATED_FILES = ["create_test_table.sql", "data.csv"]
TIMESTAMP_PREFIX = "# generated on "
SELECTION_ANCHOR = ".read ./create_test_table.sql"

EXIT_PASS, EXIT_ASSERTION, EXIT_ZERO_TESTS, EXIT_CHILD, EXIT_USAGE = 0, 1, 2, 3, 4


class RunnerError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def default_specs() -> Path:
    cache = os.getenv("XDG_CACHE_HOME", os.path.expanduser("~/.cache"))
    return Path(cache) / "exercism/configlet/problem-specifications"


def load_config(exercise_dir: Path) -> dict:
    try:
        files = json.loads((exercise_dir / ".meta/config.json").read_text())["files"]
        return {"solution": files["solution"], "test": files["test"][0], "example": files["example"]}
    except (OSError, KeyError, IndexError, json.JSONDecodeError) as exc:
        raise RunnerError(EXIT_USAGE, f"bad .meta/config.json: {exc}") from exc


def expected_uuids(exercise_dir: Path) -> list[str]:
    """Cases the generator should emit: same rule as bin/generate_tests."""
    with open(exercise_dir / ".meta/tests.toml", "rb") as fh:
        tests = tomllib.load(fh)
    replaced = {t["reimplements"] for t in tests.values() if t.get("include", True) and "reimplements" in t}
    return [u for u, t in tests.items() if t.get("include", True) and u not in replaced]


def normalise(text: str) -> list[str]:
    return [line for line in text.splitlines() if not line.startswith(TIMESTAMP_PREFIX)]


def generate_once(source_dir: Path, specs: Path, python: str, tmp_root: Path | None, timeout: float) -> dict[str, str]:
    with tempfile.TemporaryDirectory(prefix="r08-t042-gen-", dir=tmp_root) as tmp:
        tree = Path(tmp)
        (tree / "bin").mkdir()
        shutil.copy2(REPO_ROOT / "bin/generate_tests", tree / "bin/generate_tests")
        target = tree / "exercises/practice" / SLUG
        shutil.copytree(source_dir, target)
        for name in GENERATED_FILES:  # make sure we read fresh output, not the copy
            (target / name).unlink(missing_ok=True)
        # The generator finds the specs at $XDG_CACHE_HOME/exercism/configlet/problem-specifications.
        cache = tree / "cache/exercism/configlet"
        cache.mkdir(parents=True)
        (cache / "problem-specifications").symlink_to(specs.resolve())
        env = dict(os.environ, XDG_CACHE_HOME=str(tree / "cache"))
        try:
            proc = subprocess.run(
                [python, "bin/generate_tests", SLUG],
                cwd=tree, env=env, capture_output=True, text=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired as exc:
            raise RunnerError(EXIT_CHILD, f"generator timed out after {timeout}s") from exc
        if proc.returncode != 0:
            raise RunnerError(EXIT_CHILD, f"generator exited with {proc.returncode}:\n{proc.stderr.strip()}")
        out = {}
        for name in GENERATED_FILES:
            if (source_dir / ".meta" / f"template.{name.split('.')[0]}.j2").exists():
                path = target / name
                if not path.exists():
                    raise RunnerError(EXIT_CHILD, f"generator did not write {name}")
                out[name] = path.read_text()
        return out


def check_regen(source_dir: Path, specs: Path, python: str, tmp_root: Path | None, timeout: float) -> dict:
    if not (specs / "exercises" / SLUG / "canonical-data.json").exists():
        raise RunnerError(EXIT_USAGE, f"problem-specifications not found at {specs} (see --specs)")
    first = generate_once(source_dir, specs, python, tmp_root, timeout)
    second = generate_once(source_dir, specs, python, tmp_root, timeout)

    problems = []
    for name in first:
        a, b = normalise(first[name]), normalise(second[name])
        if a != b:
            problems.append(f"{name}: two generations differ\n" + "\n".join(difflib.unified_diff(a, b, "run1", "run2", lineterm="")))
        committed = normalise((source_dir / name).read_text()) if (source_dir / name).exists() else []
        if a != committed:
            problems.append(f"{name}: committed file differs from generated\n" + "\n".join(difflib.unified_diff(committed, a, "committed", "generated", lineterm="")))

    wanted = expected_uuids(source_dir)
    table = first.get("create_test_table.sql", "")
    missing = [u for u in wanted if f"'{u}'" not in table]
    if missing:
        problems.append(f"cases missing from generated create_test_table.sql: {missing}")
    timestamp_lines = sum(line.startswith(TIMESTAMP_PREFIX) for text in first.values() for line in text.splitlines())
    return {
        "generated_files": sorted(first),
        "expected_cases": len(wanted),
        "timestamp_lines_ignored": timestamp_lines,
        "problems": problems,
    }


def check_reference(source_dir: Path, reference: list[Path] | None, only: list[str] | None,
                    tmp_root: Path | None, timeout: float) -> dict:
    config = load_config(source_dir)
    sources = reference or [source_dir / p for p in config["example"]]
    if len(sources) != len(config["solution"]):
        raise RunnerError(EXIT_USAGE, "need one reference file per solution file")
    with tempfile.TemporaryDirectory(prefix="r08-t042-test-", dir=tmp_root) as tmp:
        copy = Path(tmp) / SLUG
        shutil.copytree(source_dir, copy)  # dotfiles included
        for leftover in ("output.json", "user_output.md"):
            (copy / leftover).unlink(missing_ok=True)
        for src, dest in zip(sources, config["solution"]):
            shutil.copyfile(src, copy / dest)
        if only is not None:
            test_file = copy / config["test"]
            text = test_file.read_text()
            if SELECTION_ANCHOR not in text:
                raise RunnerError(EXIT_USAGE, f"{SELECTION_ANCHOR!r} not in {config['test']}")
            keep = ", ".join("'" + u.replace("'", "''") + "'" for u in only)
            test_file.write_text(text.replace(SELECTION_ANCHOR, f"{SELECTION_ANCHOR}\nDELETE FROM tests WHERE uuid NOT IN ({keep});", 1))
        try:
            with open(copy / config["test"], "rb") as stdin:
                proc = subprocess.run(["sqlite3", "-bail"], stdin=stdin, cwd=copy,
                                      capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            raise RunnerError(EXIT_CHILD, f"sqlite3 timed out after {timeout}s") from exc
        if proc.returncode != 0:
            raise RunnerError(EXIT_CHILD, f"sqlite3 exited with {proc.returncode}:\n{proc.stderr.strip()}")
        out = copy / "output.json"
        if not out.exists():
            raise RunnerError(EXIT_CHILD, "sqlite3 did not write output.json")
        raw = out.read_text().strip()
        try:
            results = json.loads(raw) if raw else []
        except json.JSONDecodeError as exc:
            raise RunnerError(EXIT_CHILD, f"invalid output.json: {exc}") from exc
    return {
        "executed": len(results),
        "cases": [{"description": r.get("description"), "status": r.get("status")} for r in results],
        "failed": [{"description": r.get("description"), "message": r.get("message")}
                   for r in results if r.get("status") != "pass"],
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("check", nargs="?", choices=["all", "regen", "test"], default="all")
    p.add_argument("--specs", type=Path, default=default_specs(),
                   help="problem-specifications checkout (default: configlet cache)")
    p.add_argument("--python", default=sys.executable, help="interpreter with jinja2 for the generator")
    p.add_argument("--reference", type=Path, action="append", help="test this file instead of .meta/example.sql")
    p.add_argument("--only", nargs="*", metavar="UUID", help="run only these cases (none = empty selection)")
    p.add_argument("--source-dir", type=Path, default=REPO_ROOT / "exercises/practice" / SLUG, help=argparse.SUPPRESS)
    p.add_argument("--timeout", type=float, default=120.0)
    p.add_argument("--tmp-root", type=Path)
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    summary: dict = {"slug": SLUG}
    try:
        if a.check in ("all", "regen"):
            summary["regen"] = check_regen(a.source_dir, a.specs, a.python, a.tmp_root, a.timeout)
        if a.check in ("all", "test"):
            summary["test"] = check_reference(a.source_dir, a.reference, a.only, a.tmp_root, a.timeout)
    except RunnerError as exc:
        summary.update(exit=exc.code, error=str(exc))
    else:
        regen, test = summary.get("regen"), summary.get("test")
        if regen and regen["problems"]:
            summary["exit"] = EXIT_ASSERTION
        elif test and test["failed"]:
            summary["exit"] = EXIT_ASSERTION
        elif test and test["executed"] == 0:
            summary["exit"] = EXIT_ZERO_TESTS
        elif test and a.only is None and test["executed"] != len(expected_uuids(a.source_dir)):
            test["failed"].append({"description": "(case count)",
                                   "message": f"ran {test['executed']}, expected {len(expected_uuids(a.source_dir))}"})
            summary["exit"] = EXIT_ASSERTION
        else:
            summary["exit"] = EXIT_PASS

    if a.json:
        print(json.dumps(summary, indent=2))
    elif "error" in summary:
        print(f"{SLUG}: ERROR: {summary['error']}", file=sys.stderr)
    else:
        if "regen" in summary:
            r = summary["regen"]
            print(f"{SLUG}: regenerated {', '.join(r['generated_files'])} twice; "
                  f"{len(r['problems'])} problem(s); {r['expected_cases']} expected cases")
            for prob in r["problems"]:
                print("  " + prob.replace("\n", "\n  "))
        if "test" in summary:
            t = summary["test"]
            print(f"{SLUG}: {t['executed'] - len(t['failed'])}/{t['executed']} cases passed")
            for f in t["failed"]:
                print(f"  FAIL {f['description']}: {f['message']}")
    return summary["exit"]


if __name__ == "__main__":
    sys.exit(main())
