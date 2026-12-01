#!/usr/bin/env python3
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "protein-translation"
WORK_DIR = Path(__file__).resolve().parent


def run_exercise() -> dict:
    config = json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text())
    sol_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_ex = Path(tmpdir) / "protein-translation"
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


def run_micro_example(sql: str, expected: str, label: str) -> dict:
    proc = subprocess.run(
        ["sqlite3", "-bail"],
        input=sql,
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{label}: sqlite3 exited with {proc.returncode}: {proc.stderr}")
    actual = proc.stdout.strip()
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")
    return {"label": label, "expected": expected, "actual": actual}


def main() -> int:
    ex_res = run_exercise()

    micro_good = run_micro_example(
        "WITH dict(codon, amino_acid) AS (VALUES ('AUG', 'Methionine')) "
        "SELECT (SELECT amino_acid FROM dict WHERE codon = 'ZZZ') ISNULL;",
        "1",
        "isnull_check",
    )
    micro_pitfall = run_micro_example(
        "WITH dict(codon, amino_acid) AS (VALUES ('AUG', 'Methionine')) "
        "SELECT (SELECT amino_acid FROM dict WHERE codon = 'ZZZ') = NULL;",
        "",
        "eq_null_pitfall",
    )

    sqlite_ver = subprocess.check_output(["sqlite3", "--version"], text=True).strip()
    py_ver = sys.version.split()[0]

    summary = {
        "task": "R08-T057",
        "tool_versions": {"sqlite3": sqlite_ver, "python3": py_ver},
        "exercise": ex_res,
        "micro_examples": [micro_good, micro_pitfall],
    }
    (WORK_DIR / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"PASS: exercise={ex_res['passed']}/{ex_res['total_cases']}, micro_examples=2/2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
