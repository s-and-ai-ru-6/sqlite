#!/usr/bin/env python3

"""Verify and measure the proverb reference implementation."""

import json
import pathlib
import shutil
import statistics
import subprocess
import sys
import tempfile
import time


ROOT = pathlib.Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/proverb"
SIZES = (1, 4, 7)
REPETITIONS = 5


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def sql_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def expected_for(pieces: list[str]) -> str:
    if not pieces:
        return ""
    lines = [
        f"For want of a {pieces[index]} the {pieces[index + 1]} was lost."
        for index in range(len(pieces) - 1)
    ]
    lines.append(f"And all for the want of a {pieces[0]}.")
    return "\n".join(lines)


def run_sqlite(scratch: pathlib.Path, script: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["sqlite3", "-bail", "-batch"],
        input=script,
        cwd=scratch,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def run_test_suite(scratch: pathlib.Path, test_name: str) -> int:
    test_path = scratch / test_name
    with test_path.open("rb") as test_input:
        child = subprocess.run(
            ["sqlite3", "-bail", "-batch"],
            stdin=test_input,
            cwd=scratch,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    if child.returncode != 0:
        fail(
            f"sqlite3 exited {child.returncode}: "
            f"{child.stderr.decode('utf-8', 'replace')}"
        )
    output_path = scratch / "output.json"
    if not output_path.exists():
        fail("sqlite3 did not produce output.json")
    try:
        rows = json.loads(output_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        fail(f"output.json is invalid JSON: {error}")
    if not isinstance(rows, list) or not rows:
        fail("output.json contains zero test entries")
    passed = sum(row.get("status") == "pass" for row in rows)
    if passed != len(rows):
        failures = [
            f"{row.get('description', '<unknown>')}: "
            f"{row.get('message') or row.get('status')}"
            for row in rows
            if row.get("status") != "pass"
        ]
        fail(f"{passed}/{len(rows)} passed: " + "; ".join(failures))
    print(f"PASS: reference implementation passed {passed}/{len(rows)} test entries")
    return len(rows)


def correctness_and_medians(scratch: pathlib.Path, example_name: str) -> dict:
    medians = {}
    example_path = scratch / example_name

    for size in SIZES:
        pieces = [f"piece{i}" for i in range(size)]
        strings = json.dumps(pieces, separators=(",", ":"))
        expected = expected_for(pieces)

        script = (
            "DROP TABLE IF EXISTS proverb;\n"
            "CREATE TABLE proverb (strings TEXT NOT NULL, result TEXT);\n"
            f"INSERT INTO proverb(strings, result) VALUES ({sql_quote(strings)}, NULL);\n"
            f".read {example_path}\n"
            f"SELECT CASE WHEN result = {sql_quote(expected)} THEN 1 ELSE 0 END "
            "FROM proverb;\n"
        )
        correctness = run_sqlite(scratch, script)
        if correctness.returncode != 0:
            fail(
                f"size-{size} correctness run exited {correctness.returncode}: "
                f"{correctness.stderr}"
            )
        if correctness.stdout.strip() != "1":
            fail(
                f"size-{size} correctness assertion failed; "
                f"SQLite reported {correctness.stdout.strip()!r}"
            )

        durations = []
        for _ in range(REPETITIONS):
            started = time.perf_counter()
            timed = run_sqlite(scratch, script)
            elapsed_ms = (time.perf_counter() - started) * 1000
            if timed.returncode != 0:
                fail(
                    f"size-{size} timed run exited {timed.returncode}: "
                    f"{timed.stderr}"
                )
            durations.append(elapsed_ms)

        median_ms = statistics.median(durations)
        medians[size] = median_ms
        print(
            f"PASS: size {size}: {REPETITIONS} runs, "
            f"median {median_ms:.3f} ms"
        )
    return medians


def main() -> int:
    config = json.loads((EXERCISE / ".meta/config.json").read_text(encoding="utf-8"))
    solution = config["files"]["solution"]
    test = config["files"]["test"]
    example = config["files"]["example"]
    if not all(len(files) == 1 for files in (solution, test, example)):
        fail("proverb config must resolve one solution, test, and example file")

    with tempfile.TemporaryDirectory(prefix="r08-t055-proverb-") as tmp:
        scratch = pathlib.Path(tmp) / "proverb"
        shutil.copytree(EXERCISE, scratch)
        learner_stub = (scratch / solution[0]).read_text(encoding="utf-8")
        reference = (scratch / example[0]).read_text(encoding="utf-8")
        if learner_stub == reference:
            fail("learner solution unexpectedly matches the reference")
        (scratch / solution[0]).write_text(reference, encoding="utf-8")

        test_count = run_test_suite(scratch, test[0])
        medians = correctness_and_medians(scratch, example[0])

        print(
            "PASS: correctness was asserted before timing "
            f"for {len(SIZES)} valid input sizes"
        )
        print(
            "MEDIAN_MS " +
            " ".join(f"{size}={medians[size]:.3f}" for size in SIZES)
        )
        print(f"PASS: R08-T055 checks completed with {test_count} enabled cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
