#!/usr/bin/env python3
"""Evidence check for R08-T044 (anagram reference readability refactor).

Usage:  python3 work/R08-T044/check.py
Exit:   0 if every assertion holds, 1 otherwise.
Writes: work/R08-T044/results.json, work/R08-T044/outputs_before_after.json
        and work/R08-T044/versions.txt

Checks:
- the refactored reference and the original (inputs/example_before.sql) both
  pass all 16 enabled cases through tools/course_checks/r08-t044.py;
- both produce exactly the same `result` value (same order, same case) for
  every row in the fixture;
- the refactor is a pure rename: with the renames mapped back and comments
  removed, the SQL token stream is identical to the original;
- the learner stub is still unsolved, a mutant that drops the "not its own
  anagram" rule fails, and an empty selection exits 2;
- learner files are unchanged and temp files are removed around every run.
"""

from __future__ import annotations

import hashlib
import json
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RUNNER = REPO / "tools/course_checks/r08-t044.py"
EXERCISE = REPO / "exercises/practice/anagram"
AFTER = EXERCISE / ".meta/example.sql"
BEFORE = HERE / "inputs/example_before.sql"
MUTANT = HERE / "inputs/own_anagram_allowed.sql"

RENAMES = {  # new name -> original name
    "word_signature": "tmp",
    "signature": "s",
    "chars": "rcte",
    "rest": "word",
    "ch": "c",
    "subject_signature": "a",
    "candidate_signature": "b",
}


def tree_hashes() -> dict[str, str]:
    return {str(p.relative_to(EXERCISE)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(EXERCISE.rglob("*")) if p.is_file()}


def tokens(path: Path, renames: dict[str, str] | None = None) -> list[str]:
    text = re.sub(r"--[^\n]*", "", path.read_text())
    toks = re.findall(r"\w+|[^\s\w]", text)
    return [renames.get(t, t) for t in toks] if renames else toks


def fixture_outputs(reference: Path, tmp_root: Path) -> list[dict]:
    """Run fixture + reference in a temp copy; return every anagram row."""
    with tempfile.TemporaryDirectory(dir=tmp_root) as tmp:
        copy = Path(tmp) / "anagram"
        shutil.copytree(EXERCISE, copy)
        shutil.copyfile(reference, copy / "anagram.sql")
        script = ".read ./create_fixture.sql\n.read ./anagram.sql\n.mode json\nSELECT subject, candidates, result FROM anagram;\n"
        proc = subprocess.run(["sqlite3", "-bail"], input=script, cwd=copy, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr)
        return json.loads(proc.stdout)


def main() -> int:
    results, all_ok = [], True

    def record(name: str, checks: dict, **extra) -> None:
        nonlocal all_ok
        ok = all(checks.values())
        all_ok &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        for label, good in checks.items():
            if not good:
                print(f"        x {label}")
        results.append({"scenario": name, "checks": checks, "ok": ok, **extra})

    # 1. Pure rename: same token stream once the renames are mapped back.
    record("refactor is a pure rename (no logic, dependency or API change)", {
        "tokens identical after mapping renames": tokens(AFTER, RENAMES) == tokens(BEFORE),
        "refactor actually changed something": tokens(AFTER) != tokens(BEFORE),
    })

    with tempfile.TemporaryDirectory(prefix="r08-t044-check-") as tmp:
        tmp_root = Path(tmp)

        # 2. Before/after produce the same output for every fixture row.
        before_hash = tree_hashes()
        out_before = fixture_outputs(BEFORE, tmp_root)
        out_after = fixture_outputs(AFTER, tmp_root)
        (HERE / "outputs_before_after.json").write_text(
            json.dumps({"before": out_before, "after": out_after}, indent=2) + "\n")
        record("before and after give identical results on all fixture rows", {
            "same rows": out_before == out_after,
            "16 rows compared": len(out_after) == 16,
            "learner files unchanged": before_hash == tree_hashes(),
            "temp files cleaned up": not any(tmp_root.iterdir()),
        }, rows=len(out_after))

        # 3. Runner scenarios.
        scenarios = [
            ("refactored reference passes all enabled cases", [], 0),
            ("original reference passes all enabled cases", ["--reference", str(BEFORE)], 0),
            ("learner stub is still unsolved", ["--reference", str(EXERCISE / "anagram.sql")], 1),
            ("mutant without the 'not its own anagram' rule fails", ["--reference", str(MUTANT)], 1),
            ("empty test selection", ["--only"], 2),
        ]
        for name, extra, expect in scenarios:
            before = tree_hashes()
            proc = subprocess.run([sys.executable, str(RUNNER), "--json", "--tmp-root", str(tmp_root), *extra],
                                  capture_output=True, text=True, timeout=300)
            summary = json.loads(proc.stdout) if proc.stdout.strip() else None
            checks = {
                "exit status": proc.returncode == expect,
                "learner files unchanged": before == tree_hashes(),
                "temp files cleaned up": not any(tmp_root.iterdir()),
            }
            if expect == 0:
                checks["16 cases executed"] = bool(summary) and summary["executed"] == 16
            if name.startswith("mutant") and summary:
                failed = {f["name"] for f in summary["failed"]}
                checks["self-anagram cases reject it"] = any("themselves" in n for n in failed)
            record(name, checks, args=[a.replace(str(REPO) + "/", "") for a in extra],
                   expected_exit=expect, actual_exit=proc.returncode, runner_summary=summary)

    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    sqlite_version = subprocess.run(["sqlite3", "--version"], capture_output=True, text=True).stdout.strip()
    (HERE / "versions.txt").write_text(
        f"python {platform.python_version()}\nsqlite3 {sqlite_version}\nplatform {platform.platform()}\n")
    print("all checks passed" if all_ok else "SOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
