import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
EXERCISE = ROOT / "exercises/practice/resistor-color-duo"
VALIDATOR = ROOT / "tools/course_checks/r08-t048.py"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def check_metadata():
    command = [sys.executable, str(VALIDATOR)]

    result = subprocess.run(
        command, capture_output=True, text=True
    )

    require(result.returncode == 0, result.stderr)
    print(result.stdout.strip())

    cases = {
        "missing-reference.json": "Missing file (example)",
        "missing-test.json": "Missing file (test)",
        "outside-exercise.json": "Unsafe path (solution)"
    }

    for name, expected in cases.items():
        result = subprocess.run(
            command + [
                "--config", str(WORK / "fixtures" / name)
            ],
            capture_output=True,
            text=True
        )

        require(
            result.returncode == 1,
            f"{name}: incorrect exit code"
        )

        require(
            expected in result.stderr,
            f"{name}: incorrect rejection reason"
        )

        print(f"PASS: {name} correctly rejected")


def check_reference():
    config = json.loads(
        (EXERCISE / ".meta/config.json").read_text()
    )["files"]

    cases = tomllib.loads(
        (EXERCISE / ".meta/tests.toml").read_text()
    )

    expected = sum(
        case.get("include", True)
        for case in cases.values()
    )

    original = EXERCISE / config["solution"][0]
    before = original.read_bytes()

    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / "exercise"
        shutil.copytree(EXERCISE, target)

        shutil.copyfile(
            target / config["example"][0],
            target / config["solution"][0]
        )

        with (target / config["test"][0]).open() as source:
            result = subprocess.run(
                ["sqlite3", "-bail", ":memory:"],
                stdin=source,
                cwd=target,
                capture_output=True,
                text=True
            )

        require(result.returncode == 0, result.stderr)

        results = json.loads(
            (target / "output.json").read_text()
        )

        require(len(results) == expected, "Unexpected test count")

        for case in results:
            require(
                case["status"] == "pass",
                f"Reference test failed: {case}"
            )
            print("PASS:", case.get("description", case.get("name")))

        print(f"Reference tests: {len(results)}/{expected} passed")

    require(
        original.read_bytes() == before,
        "Learner solution modified"
    )

    print("PASS: Learner solution unchanged")


if __name__ == "__main__":
    check_metadata()
    check_reference()
    print("ALL CHECKS PASSED")
