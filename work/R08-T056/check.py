#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "pangram"
WORK_DIR = Path(__file__).resolve().parent


def run_impl(impl_path: Path, label: str) -> dict:
    config = json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text())
    sol_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_ex = Path(tmpdir) / "pangram"
        shutil.copytree(EXERCISE_DIR, tmp_ex)
        shutil.copy2(impl_path, tmp_ex / sol_rel)

        test_sql = (tmp_ex / test_rel).read_text()
        proc = subprocess.run(
            ["sqlite3", "-bail"],
            input=test_sql,
            text=True,
            cwd=tmp_ex,
            capture_output=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"{label}: sqlite3 exited with {proc.returncode}: {proc.stderr}"
            )

        output_file = tmp_ex / "output.json"
        if not output_file.exists():
            raise RuntimeError(f"{label}: output.json not produced")

        data = json.loads(output_file.read_text())
        cases = data if isinstance(data, list) else data.get("cases", [])
        if not cases:
            raise RuntimeError(f"{label}: zero test cases executed")

        failed = [c for c in cases if c.get("status") != "pass"]
        if failed:
            raise AssertionError(f"{label}: {len(failed)} case(s) failed: {failed}")

        return {
            "label": label,
            "total_cases": len(cases),
            "passed": len(cases),
            "cases": [
                {"name": c.get("name"), "status": c.get("status")} for c in cases
            ],
        }


def main() -> int:
    config = json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text())
    example_rel = config["files"]["example"][0]
    ref_res = run_impl(EXERCISE_DIR / example_rel, "reference")
    alt_res = run_impl(WORK_DIR / "alternative.sql", "alternative")

    if ref_res["cases"] != alt_res["cases"]:
        raise AssertionError("Reference and alternative results differ")

    sqlite_ver = subprocess.check_output(["sqlite3", "--version"], text=True).strip()
    py_ver = sys.version.split()[0]

    summary = {
        "task": "R08-T056",
        "tool_versions": {"sqlite3": sqlite_ver, "python3": py_ver},
        "reference": ref_res,
        "alternative": alt_res,
    }
    (WORK_DIR / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        f"PASS: reference={ref_res['passed']}/{ref_res['total_cases']}, "
        f"alternative={alt_res['passed']}/{alt_res['total_cases']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
