#!/usr/bin/env python3
"""
Automated verification check for Task R08-T024:
Clarify the reference implementation in hamming [exercises/practice/hamming]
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
    work_dir = repo_root / "work" / "R08-T024"
    work_dir.mkdir(parents=True, exist_ok=True)

    exercise_dir = repo_root / "exercises" / "practice" / "hamming"
    meta_config_path = exercise_dir / ".meta" / "config.json"

    if not meta_config_path.exists():
        print(f"ERROR: config.json not found at {meta_config_path}", file=sys.stderr)
        sys.exit(1)

    with open(meta_config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    files_cfg = config.get("files", {})
    solution_rel = files_cfg.get("solution", ["hamming.sql"])[0]
    test_rel = files_cfg.get("test", ["hamming_test.sql"])[0]
    example_rel = files_cfg.get("example", [".meta/example.sql"])[0]

    print("Resolved paths from config.json:")
    print(f"  Solution: {solution_rel}")
    print(f"  Test:     {test_rel}")
    print(f"  Example:  {example_rel}")

    tool_versions = get_tool_versions()
    print(f"Tool versions: {tool_versions}")

    evidence = {
        "task_id": "R08-T024",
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

    # 2. Test Refactored Reference Implementation (must pass all tests)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        shutil.copytree(exercise_dir, tmp_path, dirs_exist_ok=True)
        shutil.copyfile(tmp_path / example_rel, tmp_path / solution_rel)

        ret_code, stdout, stderr, test_results = run_test_in_dir(tmp_path, test_rel)
        print(f"Refactored reference: returncode={ret_code}, tests={len(test_results)}")

        if ret_code != 0:
            print(f"ERROR: Refactored reference exited with code {ret_code}", file=sys.stderr)
            print(f"stderr: {stderr}", file=sys.stderr)
            sys.exit(1)

        if len(test_results) == 0:
            print("ERROR: Zero tests executed for refactored reference!", file=sys.stderr)
            sys.exit(1)

        for t in test_results:
            desc = t.get("description") or t.get("name")
            status = t.get("status")
            print(f"  Test '{desc}': {status}")
            if status != "pass":
                print(f"ERROR: Test '{desc}' failed against refactored reference!", file=sys.stderr)
                sys.exit(1)

        evidence["runs"]["refactored_reference"] = {
            "returncode": ret_code,
            "test_count": len(test_results),
            "results": test_results,
        }

    # 3. Test Before/After Agreement with original baseline
    original_sql = """UPDATE hamming
SET
  error = 'strands must be of equal length'
WHERE
  LENGTH(strand1) != LENGTH(strand2);

UPDATE hamming
SET
  result = (
    WITH RECURSIVE
      rcte (string1, string2, char1, char2) AS (
        VALUES
          (strand1, strand2, '', '')
        UNION ALL
        SELECT
          SUBSTRING(string1, 2),
          SUBSTRING(string2, 2),
          SUBSTRING(string1, 1, 1),
          SUBSTRING(string2, 1, 1)
        FROM
          rcte
        WHERE
          string1 <> ''
      )
    SELECT
      COUNT(*)
    FROM
      rcte
    WHERE
      char1 != char2
  )
WHERE
  LENGTH(strand1) = LENGTH(strand2);
"""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        shutil.copytree(exercise_dir, tmp_path, dirs_exist_ok=True)
        with open(tmp_path / solution_rel, "w", encoding="utf-8") as f:
            f.write(original_sql)
        ret_code, stdout, stderr, orig_results = run_test_in_dir(tmp_path, test_rel)
        print(f"Original baseline reference: returncode={ret_code}, tests={len(orig_results)}")

        refactored_results = evidence["runs"]["refactored_reference"]["results"]
        if len(orig_results) != len(refactored_results):
            print("ERROR: Test count mismatch between original and refactored reference!", file=sys.stderr)
            sys.exit(1)

        for r_orig, r_ref in zip(orig_results, refactored_results):
            d_orig = r_orig.get("description") or r_orig.get("name")
            d_ref = r_ref.get("description") or r_ref.get("name")
            if d_orig != d_ref or r_orig.get("status") != r_ref.get("status"):
                print(f"ERROR: Discrepancy between original ({d_orig}) and refactored ({d_ref})!", file=sys.stderr)
                sys.exit(1)

        evidence["runs"]["agreement_check"] = {
            "agreed_case_count": len(orig_results),
            "status": "pass",
        }

    # Write evidence
    evidence_path = work_dir / "evidence.json"
    with open(evidence_path, "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    summary_path = work_dir / "summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("Task R08-T024 Verification Summary\n")
        f.write(f"Student: Sudhanshu Khetan (2601010435)\n")
        f.write(f"SQLite Version: {tool_versions['sqlite3']}\n")
        f.write(f"Python Version: {tool_versions['python3']}\n")
        f.write(f"Executed Test Count: {evidence['runs']['refactored_reference']['test_count']}\n")
        f.write("Refactored Reference All Pass: True\n")
        f.write("Learner Stub Unsolved: True\n")
        f.write("Before/After Outputs Agree: True\n")

    print("\nALL CHECKS PASSED SUCCESSFULLY!")
    print(f"Evidence saved to: {evidence_path} and {summary_path}")


if __name__ == "__main__":
    main()
