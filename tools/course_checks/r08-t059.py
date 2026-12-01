#!/usr/bin/env python3
from __future__ import annotations
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run_isolated(exercise_dir: Path, example_override: Path | None = None, test_override: Path | None = None) -> int:
    config = json.loads((exercise_dir / ".meta" / "config.json").read_text())
    sol_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_ex = Path(tmpdir) / exercise_dir.name
        shutil.copytree(exercise_dir, tmp_ex)

        src_example = example_override if example_override is not None else exercise_dir / example_rel
        shutil.copy2(src_example, tmp_ex / sol_rel)

        src_test = test_override if test_override is not None else tmp_ex / test_rel
        test_sql = src_test.read_text()

        proc = subprocess.run(
            ["sqlite3", "-bail"],
            input=test_sql,
            text=True,
            cwd=tmp_ex,
            capture_output=True,
        )
        if proc.returncode != 0:
            print(f"FAIL: sqlite3 exited with {proc.returncode}: {proc.stderr}", file=sys.stderr)
            return proc.returncode

        output_file = tmp_ex / "output.json"
        if not output_file.exists():
            print("FAIL: output.json not produced", file=sys.stderr)
            return 1

        data = json.loads(output_file.read_text())
        cases = data if isinstance(data, list) else data.get("cases", [])
        if not cases:
            print("FAIL: zero test cases executed", file=sys.stderr)
            return 1

        failed = [c for c in cases if c.get("status") != "pass"]
        if failed:
            print(f"FAIL: {len(failed)}/{len(cases)} case(s) failed", file=sys.stderr)
            return 1

        print(f"PASS: {len(cases)}/{len(cases)} cases passed")
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Isolated runner for phone-number")
    parser.add_argument("--exercise-dir", type=Path, default=Path(__file__).resolve().parents[2] / "exercises" / "practice" / "phone-number")
    parser.add_argument("--example", type=Path, default=None)
    parser.add_argument("--test-sql", type=Path, default=None)
    args = parser.parse_args()
    return run_isolated(args.exercise_dir, args.example, args.test_sql)


if __name__ == "__main__":
    sys.exit(main())
