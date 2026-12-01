import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/leap"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def run(exercise, reference=None, sqlite="sqlite3"):
    exercise = exercise.resolve()

    config = json.loads(
        (exercise / ".meta/config.json").read_text()
    )["files"]

    cases = tomllib.loads(
        (exercise / ".meta/tests.toml").read_text()
    )

    expected = sum(
        case.get("include", True)
        for case in cases.values()
    )

    if reference is not None:
        reference = reference.resolve()

    with tempfile.TemporaryDirectory(
        prefix="r08-t049-"
    ) as temp:
        target = Path(temp) / "leap"
        shutil.copytree(exercise, target)

        print(f"Temporary directory: {temp}", flush=True)

        solution = target / config["solution"][0]
        example = reference or target / config["example"][0]
        test = target / config["test"][0]

        shutil.copyfile(example, solution)

        output = target / "output.json"
        output.unlink(missing_ok=True)

        require(expected > 0, "Zero enabled tests")

        with test.open() as source:
            result = subprocess.run(
                [sqlite, "-bail", ":memory:"],
                stdin=source,
                cwd=target,
                capture_output=True,
                text=True
            )

        require(
            result.returncode == 0,
            f"Child exit code {result.returncode}: {result.stderr}"
        )

        require(output.is_file(), "Missing output.json")

        results = json.loads(output.read_text())

        require(isinstance(results, list), "Invalid JSON results")

        print(f"Executed cases: {len(results)}")

        require(len(results) > 0, "Zero executed tests")

        require(
            len(results) == expected,
            "Unexpected test count"
        )

        passed = sum(
            case.get("status") == "pass"
            for case in results
        )

        for case in results:
            name = case.get("description", case.get("name"))
            print(f"{case.get('status')}: {name}")

        print(f"Reference tests: {passed}/{expected} passed")

        require(passed == expected, "Test assertion failed")

    print("PASS: Temporary directory cleaned")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--exercise", type=Path, default=EXERCISE
    )
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--sqlite", default="sqlite3")
    args = parser.parse_args()

    try:
        return run(args.exercise, args.reference, args.sqlite)
    except KeyboardInterrupt:
        print("FAIL: Execution interrupted", file=sys.stderr)
        return 130
    except (AssertionError, OSError, ValueError, KeyError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
