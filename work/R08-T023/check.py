#!/usr/bin/env python3
"""
Automated verification check for Task R08-T023:
Mutation-driven regression for exercises/practice/etl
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
    work_dir = repo_root / "work" / "R08-T023"
    work_dir.mkdir(parents=True, exist_ok=True)

    exercise_dir = repo_root / "exercises" / "practice" / "etl"
    meta_config_path = exercise_dir / ".meta" / "config.json"

    if not meta_config_path.exists():
        print(f"ERROR: config.json not found at {meta_config_path}", file=sys.stderr)
        sys.exit(1)

    with open(meta_config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    files_cfg = config.get("files", {})
    solution_rel = files_cfg.get("solution", ["etl.sql"])[0]
    test_rel = files_cfg.get("test", ["etl_test.sql"])[0]
    example_rel = files_cfg.get("example", [".meta/example.sql"])[0]

    print(f"Resolved paths from config.json:")
    print(f"  Solution: {solution_rel}")
    print(f"  Test:     {test_rel}")
    print(f"  Example:  {example_rel}")

    tool_versions = get_tool_versions()
    print(f"Tool versions: {tool_versions}")

    evidence = {
        "task_id": "R08-T023",
        "student": "Sudhanshu Khetan (2601010435)",
        "tool_versions": tool_versions,
        "runs": {},
    }

    # 1. Test Learner Stub (must NOT pass all tests / must be unsolved)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        # Copy exercise including dotfiles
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

    # 2. Test Reference Implementation (must pass all tests)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        shutil.copytree(exercise_dir, tmp_path, dirs_exist_ok=True)
        # Substitute reference implementation
        shutil.copyfile(tmp_path / example_rel, tmp_path / solution_rel)

        ret_code, stdout, stderr, test_results = run_test_in_dir(tmp_path, test_rel)
        print(f"Reference implementation: returncode={ret_code}, tests={len(test_results)}")

        if ret_code != 0:
            print(f"ERROR: Reference implementation exited with returncode {ret_code}", file=sys.stderr)
            print(f"stderr: {stderr}", file=sys.stderr)
            sys.exit(1)

        if len(test_results) == 0:
            print("ERROR: Zero tests executed for reference implementation!", file=sys.stderr)
            sys.exit(1)

        for t in test_results:
            name = t.get("name")
            status = t.get("status")
            print(f"  Test '{name}': {status}")
            if status != "pass":
                print(f"ERROR: Test '{name}' did not pass against reference implementation!", file=sys.stderr)
                sys.exit(1)

        evidence["runs"]["reference"] = {
            "returncode": ret_code,
            "test_count": len(test_results),
            "results": test_results,
        }

    # 3. Test Mutant Implementation (must fail the single letter test)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        shutil.copytree(exercise_dir, tmp_path, dirs_exist_ok=True)

        # Create deliberate mutant: omit '+ 0' numeric coercion
        with open(tmp_path / example_rel, "r", encoding="utf-8") as f:
            ref_sql = f.read()

        mutant_sql = ref_sql.replace(
            "TRIM(path, '$.\"') + 0",
            "TRIM(path, '$.\"')"
        )
        if mutant_sql == ref_sql:
            print("ERROR: Failed to create mutant SQL substitution!", file=sys.stderr)
            sys.exit(1)

        with open(tmp_path / solution_rel, "w", encoding="utf-8") as f:
            f.write(mutant_sql)

        ret_code, stdout, stderr, test_results = run_test_in_dir(tmp_path, test_rel)
        print(f"Mutant implementation: returncode={ret_code}, tests={len(test_results)}")

        single_letter_test = next(
            (t for t in test_results if t.get("name") == "single letter"), None
        )

        if not single_letter_test:
            print("ERROR: 'single letter' test case not found in mutant results!", file=sys.stderr)
            sys.exit(1)

        print(f"Mutant 'single letter' status: {single_letter_test.get('status')}")
        print(f"Mutant 'single letter' message: {single_letter_test.get('message')}")

        if single_letter_test.get("status") != "fail":
            print("ERROR: Mutant was not rejected by 'single letter' test!", file=sys.stderr)
            sys.exit(1)

        evidence["runs"]["mutant"] = {
            "mutant_diff": "- TRIM(path, '$.\"') + 0\n+ TRIM(path, '$.\"')",
            "returncode": ret_code,
            "rejecting_test": single_letter_test,
            "all_results": test_results,
        }

    # Write evidence files in work/R08-T023/
    evidence_path = work_dir / "evidence.json"
    with open(evidence_path, "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    summary_path = work_dir / "summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(f"Task R08-T023 Verification Summary\n")
        f.write(f"Student: Sudhanshu Khetan (2601010435)\n")
        f.write(f"SQLite Version: {tool_versions['sqlite3']}\n")
        f.write(f"Python Version: {tool_versions['python3']}\n")
        f.write(f"Executed Test Count: {evidence['runs']['reference']['test_count']}\n")
        f.write(f"Reference All Pass: True\n")
        f.write(f"Learner Stub Unsolved: True\n")
        f.write(f"Mutant Rejected: True (by 'single letter')\n")
        f.write(f"Rejecting Message: {evidence['runs']['mutant']['rejecting_test'].get('message')}\n")

    print("\nALL CHECKS PASSED SUCCESSFULLY!")
    print(f"Evidence saved to: {evidence_path} and {summary_path}")


if __name__ == "__main__":
    main()
