import hashlib
import os
import signal
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
RUNNER = ROOT / "tools/course_checks/r08-t049.py"
EXERCISE = ROOT / "exercises/practice/leap"
COMMAND = [sys.executable, str(RUNNER)]


def hashes():
    return {
        str(path.relative_to(EXERCISE)):
        hashlib.sha256(path.read_bytes()).hexdigest()
        for path in EXERCISE.rglob("*")
        if path.is_file()
    }


def check_cleanup(output):
    paths = [
        line.split(": ", 1)[1]
        for line in output.splitlines()
        if line.startswith("Temporary directory: ")
    ]

    assert len(paths) == 1, "Missing temporary directory evidence"
    assert not Path(paths[0]).exists(), "Temporary directory leaked"


def check(name, arguments, code, expected):
    result = subprocess.run(
        COMMAND + arguments,
        capture_output=True,
        text=True,
        timeout=30
    )

    output = result.stdout + result.stderr
    print(output.strip())

    assert result.returncode == code, name
    assert expected in output, name
    check_cleanup(output)

    print(f"PASS: {name}")
    print()


def check_interrupt(folder):
    slow = folder / "slow-sqlite"
    slow.write_text("#!/bin/sh\nexec sleep 60\n")
    slow.chmod(0o755)

    process = subprocess.Popen(
        COMMAND + ["--sqlite", str(slow)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True
    )

    try:
        first = process.stdout.readline()
        time.sleep(1)
        os.killpg(process.pid, signal.SIGINT)
        remaining, _ = process.communicate(timeout=10)
        output = first + remaining

        print(output.strip())

        assert process.returncode == 130
        check_cleanup(output)
        print("PASS: Interrupted execution and cleanup")
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


before = hashes()

check(
    "Correct reference",
    [], 0, "Reference tests: 9/9 passed"
)

check(
    "Incorrect reference rejected",
    ["--reference", str(WORK / "fixtures/incorrect.sql")],
    1, "Test assertion failed"
)

check(
    "Child process failure detected",
    ["--sqlite", "/bin/false"],
    1, "Child exit code 1"
)

with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    target = folder / "leap"
    shutil.copytree(EXERCISE, target)
    (target / ".meta/tests.toml").write_text("")

    check(
        "Zero enabled tests rejected",
        ["--exercise", str(target)],
        1, "Zero enabled tests"
    )

    empty = folder / "empty-sqlite"
    empty.write_text("#!/bin/sh\nprintf '[]' > output.json\n")
    empty.chmod(0o755)

    check(
        "Zero executed tests rejected",
        ["--sqlite", str(empty)],
        1, "Zero executed tests"
    )

    check_interrupt(folder)

assert hashes() == before, "Original exercise files modified"

print("PASS: All original file hashes unchanged")
print("ALL CHECKS PASSED")
