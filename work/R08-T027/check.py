#!/usr/bin/env python3
"""
Automated verification check for Task R08-T027:
Add SQLite-specific guidance for binary-search [exercises/practice/binary-search]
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


def run_sql_query(query: str):
    res = subprocess.run(
        ["sqlite3", ":memory:", query],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def main():
    repo_root = Path(__file__).resolve().parent.parent.parent
    work_dir = repo_root / "work" / "R08-T027"
    work_dir.mkdir(parents=True, exist_ok=True)

    exercise_dir = repo_root / "exercises" / "practice" / "binary-search"
    meta_config_path = exercise_dir / ".meta" / "config.json"

    if not meta_config_path.exists():
        print(f"ERROR: config.json not found at {meta_config_path}", file=sys.stderr)
        sys.exit(1)

    with open(meta_config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    files_cfg = config.get("files", {})
    solution_rel = files_cfg.get("solution", ["binary-search.sql"])[0]
    test_rel = files_cfg.get("test", ["binary-search_test.sql"])[0]
    example_rel = files_cfg.get("example", [".meta/example.sql"])[0]

    print("Resolved paths from config.json:")
    print(f"  Solution: {solution_rel}")
    print(f"  Test:     {test_rel}")
    print(f"  Example:  {example_rel}")

    tool_versions = get_tool_versions()
    print(f"Tool versions: {tool_versions}")

    evidence = {
        "task_id": "R08-T027",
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

    # 2. Test Reference Implementation (must pass all 11 tests)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        shutil.copytree(exercise_dir, tmp_path, dirs_exist_ok=True)
        shutil.copyfile(tmp_path / example_rel, tmp_path / solution_rel)

        ret_code, stdout, stderr, test_results = run_test_in_dir(tmp_path, test_rel)
        print(f"Reference implementation: returncode={ret_code}, tests={len(test_results)}")

        if ret_code != 0:
            print(f"ERROR: Reference implementation exited with code {ret_code}", file=sys.stderr)
            print(f"stderr: {stderr}", file=sys.stderr)
            sys.exit(1)

        if len(test_results) == 0:
            print("ERROR: Zero tests executed for reference implementation!", file=sys.stderr)
            sys.exit(1)

        for t in test_results:
            desc = t.get("description") or t.get("name")
            status = t.get("status")
            print(f"  Test '{desc}': {status}")
            if status != "pass":
                print(f"ERROR: Test '{desc}' failed against reference!", file=sys.stderr)
                sys.exit(1)

        evidence["runs"]["reference"] = {
            "returncode": ret_code,
            "test_count": len(test_results),
            "results": test_results,
        }

    # 3. Assert Micro-Example 1 (UNION set semantics)
    micro1_sql = """
WITH RECURSIVE seq(val) AS (
  VALUES (1), (1)
  UNION
  SELECT val + 1 FROM seq WHERE val < 3
)
SELECT json_group_array(val) FROM seq;
"""
    output1 = run_sql_query(micro1_sql)
    expected1 = "[1,2,3]"
    print(f"Micro-example 1 (UNION): actual={output1}, expected={expected1}")
    if output1 != expected1:
        print(f"ERROR: Micro-example 1 output '{output1}' != expected '{expected1}'", file=sys.stderr)
        sys.exit(1)

    # 4. Assert Micro-Example 2 (UNION ALL multiset semantics)
    micro2_sql = """
WITH RECURSIVE seq(val) AS (
  VALUES (1), (1)
  UNION ALL
  SELECT val + 1 FROM seq WHERE val < 3
)
SELECT json_group_array(val) FROM seq;
"""
    output2 = run_sql_query(micro2_sql)
    expected2 = "[1,1,2,2,3,3]"
    print(f"Micro-example 2 (UNION ALL): actual={output2}, expected={expected2}")
    if output2 != expected2:
        print(f"ERROR: Micro-example 2 output '{output2}' != expected '{expected2}'", file=sys.stderr)
        sys.exit(1)

    evidence["runs"]["micro_examples"] = {
        "micro1_union": {"sql": micro1_sql.strip(), "output": output1, "expected": expected1},
        "micro2_union_all": {"sql": micro2_sql.strip(), "output": output2, "expected": expected2},
        "agreement": True,
    }

    # 5. Check Hints Documentation
    hints_path = exercise_dir / ".docs" / "hints.md"
    if not hints_path.exists():
        print("ERROR: exercises/practice/binary-search/.docs/hints.md missing!", file=sys.stderr)
        sys.exit(1)

    with open(hints_path, "r", encoding="utf-8") as f:
        hints_content = f.read()

    assert "UNION" in hints_content
    assert "[1,2,3]" in hints_content
    assert "[1,1,2,2,3,3]" in hints_content
    assert "https://www.sqlite.org/lang_with.html" in hints_content

    # Write evidence
    evidence_path = work_dir / "evidence.json"
    with open(evidence_path, "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    summary_path = work_dir / "summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("Task R08-T027 Verification Summary\n")
        f.write(f"Student: Sudhanshu Khetan (2601010435)\n")
        f.write(f"SQLite Version: {tool_versions['sqlite3']}\n")
        f.write(f"Python Version: {tool_versions['python3']}\n")
        f.write(f"Executed Test Count: {evidence['runs']['reference']['test_count']}\n")
        f.write("Reference All Pass: True\n")
        f.write("Learner Stub Unsolved: True\n")
        f.write(f"Micro-Example 1 (UNION): {output1} (matches expected)\n")
        f.write(f"Micro-Example 2 (UNION ALL): {output2} (matches expected)\n")
        f.write("Both Micro-Examples Asserted & Agree with Published Hint: True\n")

    print("\nALL CHECKS PASSED SUCCESSFULLY!")
    print(f"Evidence saved to: {evidence_path} and {summary_path}")


if __name__ == "__main__":
    main()
