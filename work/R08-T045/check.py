import json
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
EXERCISE = ROOT / "exercises/practice/isogram"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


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

    require(expected > 0, "Zero enabled tests")

    original = EXERCISE / config["solution"][0]
    before = original.read_bytes()

    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / "isogram"
        shutil.copytree(EXERCISE, target)

        shutil.copyfile(
            target / config["example"][0],
            target / config["solution"][0]
        )

        output = target / "output.json"
        output.unlink(missing_ok=True)

        with (target / config["test"][0]).open() as source:
            result = subprocess.run(
                ["sqlite3", "-batch", "-bail", ":memory:"],
                stdin=source,
                cwd=target,
                capture_output=True,
                text=True
            )

        require(result.returncode == 0, result.stderr)
        require(output.is_file(), "Missing output.json")

        results = json.loads(output.read_text())

        require(isinstance(results, list), "Invalid results")
        require(len(results) > 0, "Zero executed tests")
        require(len(results) == expected, "Unexpected test count")

        print(f"Executed cases: {len(results)}")

        for case in results:
            require(
                case["status"] == "pass",
                f"Failed: {case}"
            )
            print("PASS:", case.get("description", case.get("name")))

        print(f"Reference tests: {len(results)}/{expected} passed")

    require(
        original.read_bytes() == before,
        "Learner solution modified"
    )

    print("PASS: Learner solution unchanged")


if __name__ == "__main__":
    check_reference()
    print("ALL CHECKS PASSED")
