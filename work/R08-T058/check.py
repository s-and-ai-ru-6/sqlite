#!/usr/bin/env python3
from __future__ import annotations
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "grade-school"
CHECKER = REPO_ROOT / "tools" / "course_checks" / "r08-t058.py"
WORK_DIR = Path(__file__).resolve().parent


def run_checker(ex_dir: Path, cfg_path: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(CHECKER), str(ex_dir)]
    if cfg_path is not None:
        cmd.append(str(cfg_path))
    return subprocess.run(cmd, text=True, capture_output=True)


def test_fixtures() -> list[dict]:
    results = []
    real = run_checker(EXERCISE_DIR)
    if real.returncode != 0:
        raise AssertionError(f"Real config failed: {real.stderr}")
    results.append({"fixture": "real_config", "expected_ok": True, "returncode": real.returncode})

    fixtures = {
        "missing_reference": {"files": {"solution": ["grade-school.sql"], "test": ["grade-school_test.sql"], "example": [".meta/nonexistent.sql"]}},
        "missing_test": {"files": {"solution": ["grade-school.sql"], "test": ["nonexistent_test.sql"], "example": [".meta/example.sql"]}},
        "outside_exercise": {"files": {"solution": ["../outside.sql"], "test": ["grade-school_test.sql"], "example": [".meta/example.sql"]}},
    }
    with tempfile.TemporaryDirectory() as tmpdir:
        for name, data in fixtures.items():
            cfg_file = Path(tmpdir) / f"{name}.json"
            cfg_file.write_text(json.dumps(data))
            proc = run_checker(EXERCISE_DIR, cfg_file)
            if proc.returncode == 0:
                raise AssertionError(f"Fixture {name} unexpectedly passed")
            results.append({"fixture": name, "expected_ok": False, "returncode": proc.returncode})
    return results


def run_exercise() -> dict:
    config = json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text())
    sol_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_ex = Path(tmpdir) / "grade-school"
        shutil.copytree(EXERCISE_DIR, tmp_ex)
        shutil.copy2(EXERCISE_DIR / example_rel, tmp_ex / sol_rel)

        test_sql = (tmp_ex / test_rel).read_text()
        proc = subprocess.run(
            ["sqlite3", "-bail"],
            input=test_sql,
            text=True,
            cwd=tmp_ex,
            capture_output=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"sqlite3 exited with {proc.returncode}: {proc.stderr}")

        output_file = tmp_ex / "output.json"
        if not output_file.exists():
            raise RuntimeError("output.json not produced")

        data = json.loads(output_file.read_text())
        cases = data if isinstance(data, list) else data.get("cases", [])
        if not cases:
            raise RuntimeError("zero test cases executed")

        failed = [c for c in cases if c.get("status") != "pass"]
        if failed:
            raise AssertionError(f"{len(failed)} case(s) failed: {failed}")

        return {"total_cases": len(cases), "passed": len(cases)}


def main() -> int:
    fixture_res = test_fixtures()
    ex_res = run_exercise()
    sqlite_ver = subprocess.check_output(["sqlite3", "--version"], text=True).strip()
    py_ver = sys.version.split()[0]

    summary = {
        "task": "R08-T058",
        "tool_versions": {"sqlite3": sqlite_ver, "python3": py_ver},
        "fixtures": fixture_res,
        "exercise": ex_res,
    }
    (WORK_DIR / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"PASS: fixtures={len(fixture_res)}/4, exercise={ex_res['passed']}/{ex_res['total_cases']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
