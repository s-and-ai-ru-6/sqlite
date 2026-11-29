#!/usr/bin/env python3
"""
Automated verification check for Task R08-T026:
Explain two approaches to saddle-points in SQLite [exercises/practice/saddle-points]
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def get_tool_versions():
    sqlite_ver = subprocess.check_output(["sqlite3", "--version"], text=True).strip()
    python_ver = sys.version.replace("\n", " ")
    return {"sqlite3": sqlite_ver, "python3": python_ver}


def run_test_in_dir(target_dir: Path, test_file: str):
    cmd = f"sqlite3 -bail < {test_file}"
    res = subprocess.run(
        cmd,
        shell=True,
        cwd=target_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    output_json_path = target_dir / "output.json"
    output_data = []
    if output_json_path.exists():
        try:
            with open(output_json_path, "r", encoding="utf-8") as f:
                output_data = json.load(f)
        except Exception as e:
            output_data = [{"error": f"Failed to parse output.json: {e}"}]
    return res.returncode, res.stdout, res.stderr, output_data


def main():
    repo_root = Path(__file__).resolve().parent.parent.parent
    work_dir = repo_root / "work" / "R08-T026"
    work_dir.mkdir(parents=True, exist_ok=True)

    exercise_dir = repo_root / "exercises" / "practice" / "saddle-points"
    meta_config_path = exercise_dir / ".meta" / "config.json"

    if not meta_config_path.exists():
        print(f"ERROR: config.json not found at {meta_config_path}", file=sys.stderr)
        sys.exit(1)

    with open(meta_config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    files_cfg = config.get("files", {})
    solution_rel = files_cfg.get("solution", ["saddle-points.sql"])[0]
    test_rel = files_cfg.get("test", ["saddle-points_test.sql"])[0]
    example_rel = files_cfg.get("example", [".meta/example.sql"])[0]

    print("Resolved paths from config.json:")
    print(f"  Solution: {solution_rel}")
    print(f"  Test:     {test_rel}")
    print(f"  Example:  {example_rel}")

    tool_versions = get_tool_versions()
    print(f"Tool versions: {tool_versions}")

    evidence = {
        "task_id": "R08-T026",
        "student": "Sudhanshu Khetan (2601010435)",
        "tool_versions": tool_versions,
        "runs": {},
    }

    # 1. Test Learner Stub (must NOT pass all tests)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        shutil.copytree(exercise_dir, tmp_path, dirs_exist_ok=True)
        ret_code, stdout, stderr, test_results = run_test_in_dir(tmp_path, test_rel)
        pass_count = sum(1 for t in test_results if t.get("status") == "pass")
        print(f"Learner stub test: {pass_count}/{len(test_results)} passed (returncode: {ret_code})")
        if pass_count == len(test_results) and len(test_results) > 0:
            print("ERROR: Learner stub unexpectedly passed all tests!", file=sys.stderr)
            sys.exit(1)
        evidence["runs"]["learner_stub"] = {
            "returncode": ret_code,
            "pass_count": pass_count,
            "total_count": len(test_results),
            "unsolved": True,
        }

    # 2. Test Approach 1: Reference Implementation (must pass all 9 tests)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        shutil.copytree(exercise_dir, tmp_path, dirs_exist_ok=True)
        shutil.copyfile(tmp_path / example_rel, tmp_path / solution_rel)

        ret_code, stdout, stderr, test_results_ref = run_test_in_dir(tmp_path, test_rel)
        print(f"Approach 1 (Reference): returncode={ret_code}, tests={len(test_results_ref)}")

        if ret_code != 0:
            print(f"ERROR: Reference implementation exited with code {ret_code}", file=sys.stderr)
            print(f"stderr: {stderr}", file=sys.stderr)
            sys.exit(1)

        if len(test_results_ref) == 0:
            print("ERROR: Zero tests executed for reference implementation!", file=sys.stderr)
            sys.exit(1)

        for t in test_results_ref:
            desc = t.get("description") or t.get("name")
            status = t.get("status")
            print(f"  Test '{desc}': {status}")
            if status != "pass":
                print(f"ERROR: Test '{desc}' failed against reference!", file=sys.stderr)
                sys.exit(1)

        evidence["runs"]["approach1_reference"] = {
            "returncode": ret_code,
            "test_count": len(test_results_ref),
            "results": test_results_ref,
        }

    # 3. Test Approach 2: Alternative Window Functions (must also pass all 9 tests)
    alt_sql_path = work_dir / "alternative.sql"
    with open(alt_sql_path, "r", encoding="utf-8") as f:
        alt_sql = f.read()

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        shutil.copytree(exercise_dir, tmp_path, dirs_exist_ok=True)
        with open(tmp_path / solution_rel, "w", encoding="utf-8") as f:
            f.write(alt_sql)

        ret_code, stdout, stderr, test_results_alt = run_test_in_dir(tmp_path, test_rel)
        print(f"Approach 2 (Alternative Window Functions): returncode={ret_code}, tests={len(test_results_alt)}")

        if ret_code != 0:
            print(f"ERROR: Alternative implementation exited with code {ret_code}", file=sys.stderr)
            print(f"stderr: {stderr}", file=sys.stderr)
            sys.exit(1)

        if len(test_results_alt) == 0:
            print("ERROR: Zero tests executed for alternative implementation!", file=sys.stderr)
            sys.exit(1)

        for t in test_results_alt:
            desc = t.get("description") or t.get("name")
            status = t.get("status")
            if status != "pass":
                print(f"ERROR: Test '{desc}' failed against alternative!", file=sys.stderr)
                sys.exit(1)

        evidence["runs"]["approach2_alternative"] = {
            "returncode": ret_code,
            "test_count": len(test_results_alt),
            "results": test_results_alt,
        }

    # 4. Compare outputs of both approaches
    if len(test_results_ref) != len(test_results_alt):
        print("ERROR: Test count mismatch between approaches!", file=sys.stderr)
        sys.exit(1)

    for r_ref, r_alt in zip(test_results_ref, test_results_alt):
        d_ref = r_ref.get("description") or r_ref.get("name")
        d_alt = r_alt.get("description") or r_alt.get("name")
        if d_ref != d_alt or r_ref.get("status") != r_alt.get("status"):
            print(f"ERROR: Divergence between Approach 1 and Approach 2 on test '{d_ref}'!", file=sys.stderr)
            sys.exit(1)

    # 5. Check hints documentation
    hints_path = exercise_dir / ".docs" / "hints.md"
    if not hints_path.exists():
        print("ERROR: exercises/practice/saddle-points/.docs/hints.md missing!", file=sys.stderr)
        sys.exit(1)

    with open(hints_path, "r", encoding="utf-8") as f:
        hints_content = f.read()

    assert "Approach 1" in hints_content and "Approach 2" in hints_content
    assert "Trade-Off" in hints_content or "Trade-off" in hints_content
    assert "Worked Example" in hints_content

    # Write evidence
    evidence_path = work_dir / "evidence.json"
    with open(evidence_path, "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    summary_path = work_dir / "summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("Task R08-T026 Verification Summary\n")
        f.write(f"Student: Sudhanshu Khetan (2601010435)\n")
        f.write(f"SQLite Version: {tool_versions['sqlite3']}\n")
        f.write(f"Python Version: {tool_versions['python3']}\n")
        f.write(f"Executed Test Count: {len(test_results_ref)}\n")
        f.write("Approach 1 (Reference) All Pass: True\n")
        f.write("Approach 2 (Alternative Window Functions) All Pass: True\n")
        f.write("Both Approaches Agree 100%: True\n")
        f.write("Learner Stub Unsolved: True\n")
        f.write("Hints Documentation Present & Verified: True\n")

    print("\nALL CHECKS PASSED SUCCESSFULLY!")
    print(f"Evidence saved to: {evidence_path} and {summary_path}")


if __name__ == "__main__":
    main()
