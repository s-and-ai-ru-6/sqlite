import json
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
EXERCISE = ROOT / "exercises/practice/meetup"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def run_approach(name, implementation):
    config = json.loads(
        (EXERCISE / ".meta/config.json").read_text()
    )["files"]

    cases = tomllib.loads(
        (EXERCISE / ".meta/tests.toml").read_text()
    )

    enabled = {
        uuid for uuid, case in cases.items()
        if case.get("include", True)
    }

    require(len(enabled) > 0, "Zero enabled tests")

    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / "meetup"
        shutil.copytree(EXERCISE, target)

        shutil.copyfile(
            implementation,
            target / config["solution"][0]
        )

        output = target / "output.json"
        output.unlink(missing_ok=True)

        script = (target / config["test"][0]).read_text()

        script += """
.mode json
.once actual-cases.json
SELECT t.uuid, t.name, t.year, t.month, t.week,
       t.dayofweek, t.expected, m.result AS actual
FROM tests AS t
LEFT JOIN meetup AS m
ON t.year = m.year
AND t.month = m.month
AND t.week = m.week
AND t.dayofweek = m.dayofweek
ORDER BY t.uuid;
"""

        result = subprocess.run(
            ["sqlite3", "-batch", "-bail", ":memory:"],
            input=script,
            cwd=target,
            capture_output=True,
            text=True
        )

        require(result.returncode == 0, result.stderr)
        require(output.is_file(), "Missing output.json")

        results = json.loads(output.read_text())

        require(isinstance(results, list), "Invalid results")
        require(len(results) > 0, "Zero executed tests")
        require(
            len(results) == len(enabled),
            "Unexpected test count"
        )

        for case in results:
            require(
                case["status"] == "pass",
                f"{name}: Failed case: {case}"
            )

        actual = json.loads(
            (target / "actual-cases.json").read_text()
        )

        require(len(actual) == len(enabled), "Evidence count mismatch")
        require(
            {case["uuid"] for case in actual} == enabled,
            "Canonical test identities mismatch"
        )

        for case in actual:
            require(
                case["expected"] == case["actual"],
                f"Date mismatch: {case}"
            )

        (WORK / f"{name}-results.json").write_text(
            json.dumps(results, indent=2) + "\n"
        )

        (WORK / f"{name}-cases.json").write_text(
            json.dumps(actual, indent=2) + "\n"
        )

        print(f"{name}: {len(results)}/{len(enabled)} passed")

        return actual


original = EXERCISE / "meetup.sql"
before = original.read_bytes()

config = json.loads(
    (EXERCISE / ".meta/config.json").read_text()
)["files"]

require(
    (WORK / "approach-a.sql").read_bytes()
    == (EXERCISE / config["example"][0]).read_bytes(),
    "Reference copy differs from maintained example"
)

first = run_approach("approach-a", WORK / "approach-a.sql")
second = run_approach("approach-b", WORK / "approach-b.sql")

require(first == second, "Implementations disagree")
require(original.read_bytes() == before, "Learner solution modified")

print(f"PASS: Both approaches agree on all {len(first)} cases")
print("PASS: Expected and actual dates match")
print("PASS: Learner solution unchanged")
print("ALL CHECKS PASSED")
