import csv
import json
import shutil
import sqlite3
import statistics
import string
import tempfile
import time
from pathlib import Path

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
EXERCISE = ROOT / "exercises/practice/isogram"

SIZES = (64, 256, 1024)
REPETITIONS = 7


def expected_result(phrase):
    letters = [
        char.lower() for char in phrase
        if char in string.ascii_letters
    ]
    return int(len(letters) == len(set(letters)))


def execute(sql, phrase, expected, timed=False):
    connection = sqlite3.connect(":memory:")

    try:
        connection.execute(
            "CREATE TABLE isogram (phrase TEXT, is_isogram INT)"
        )
        connection.execute(
            "INSERT INTO isogram VALUES (?, NULL)", (phrase,)
        )
        connection.commit()

        start = time.perf_counter_ns()
        connection.executescript(sql)
        elapsed = time.perf_counter_ns() - start

        actual = connection.execute(
            "SELECT is_isogram FROM isogram"
        ).fetchone()[0]

        assert actual == expected, (
            f"Expected {expected}, received {actual}"
        )

        return elapsed / 1_000_000, actual
    finally:
        connection.close()


measurements = []
summary = []
inputs = []

with tempfile.TemporaryDirectory() as temp:
    reference = Path(temp) / "example.sql"
    shutil.copyfile(EXERCISE / ".meta/example.sql", reference)
    sql = reference.read_text()

    for size in SIZES:
        base = string.ascii_lowercase
        padding = (" -" * size)[:size - len(base)]
        valid = base + padding
        duplicate = valid[:-1] + "A"

        for name, phrase in (
            ("isogram", valid),
            ("non-isogram", duplicate)
        ):
            expected = expected_result(phrase)
            assert len(phrase) == size
            assert expected == int(name == "isogram")

            _, actual = execute(sql, phrase, expected)

            inputs.append({
                "size": size,
                "case": name,
                "phrase": phrase,
                "expected": expected,
                "actual": actual
            })

            timings = []

            for repetition in range(1, REPETITIONS + 1):
                execute(sql, phrase, expected)

                elapsed, actual = execute(
                    sql, phrase, expected, timed=True
                )

                timings.append(elapsed)
                measurements.append([
                    size, name, repetition,
                    elapsed, expected, actual
                ])

            median = statistics.median(timings)
            summary.append([size, name, REPETITIONS, median])

            print(
                f"Size: {size:4d} | "
                f"{name:11s} | "
                f"Runs: {REPETITIONS} | "
                f"Median: {median:.6f} ms | PASS"
            )

(WORK / "benchmark-inputs.json").write_text(
    json.dumps(inputs, indent=2) + "\n"
)

with (WORK / "benchmark-raw.csv").open("w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow([
        "size", "case", "repetition",
        "elapsed_ms", "expected", "actual"
    ])
    writer.writerows(measurements)

with (WORK / "benchmark-summary.csv").open("w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow([
        "size", "case", "repetitions", "median_ms"
    ])
    writer.writerows(summary)

print("SQLite runtime:", sqlite3.sqlite_version)
print("Timed measurements:", len(measurements))
print("ALL BENCHMARK CHECKS PASSED")
