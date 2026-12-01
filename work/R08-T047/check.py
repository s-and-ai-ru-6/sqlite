import json
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
EXERCISE = ROOT / "exercises/practice/series"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def run_sql(sql_file, directory, micro=False):
    command = ["sqlite3", "-bail"]
    if micro:
        command += ["-batch", "-noheader", "-list"]
    command.append(":memory:")

    with sql_file.open() as source:
        result = subprocess.run(
            command,
            stdin=source,
            cwd=directory,
            text=True,
            capture_output=True
        )

    require(
        result.returncode == 0,
        f"SQLite failed: {result.stderr}"
    )
    return result.stdout


def check_micro_examples():
    for name in ("union-all", "union"):
        expected = (WORK / f"{name}.expected.txt").read_text()
        actual = run_sql(
            WORK / f"{name}.sql", WORK, micro=True
        )

        require(actual == expected, f"{name}: output mismatch")
        print(f"PASS: {name}")


def check_reference():
    config = json.loads(
        (EXERCISE / ".meta/config.json").read_text()
    )["files"]

    cases = tomllib.loads(
        (EXERCISE / ".meta/tests.toml").read_text()
    )

    expected_count = sum(
        case.get("include", True)
        for case in cases.values()
    )

    require(expected_count > 0, "No enabled tests")

    original = EXERCISE / config["solution"][0]
    original_content = original.read_bytes()

    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / "series"
        shutil.copytree(EXERCISE, target)

        shutil.copyfile(
            target / config["example"][0],
            target / config["solution"][0]
        )

        run_sql(target / config["test"][0], target)

        results = json.loads(
            (target / "output.json").read_text()
        )

        require(
            len(results) == expected_count,
            "Unexpected test count"
        )

        for case in results:
            require(
                case["status"] == "pass",
                f"Failed: {case['description']}"
            )
            print(f"PASS: {case['description']}")

        print(f"Reference tests: {len(results)}/{expected_count} passed")

    require(
        original.read_bytes() == original_content,
        "Learner solution was modified"
    )

    print("PASS: Learner solution unchanged")


if __name__ == "__main__":
    check_micro_examples()
    check_reference()
    print("ALL CHECKS PASSED")
