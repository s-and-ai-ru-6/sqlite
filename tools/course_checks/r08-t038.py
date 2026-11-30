#!/usr/bin/env python3
"""Validate the file metadata of one exercise (R08-T038).

Reads the `files` object of <exercise>/.meta/config.json and, for every declared
path, rejects absolute paths, `..` traversal and anything that resolves (symlinks
included) outside the exercise directory, then checks that the file exists.
It also follows the test script's `.read`/`.import` directives, which is how the
runner reaches files that config.json does not list (create_fixture.sql,
create_test_table.sql, data.csv).

Usage:  python3 tools/course_checks/r08-t038.py exercises/practice/scrabble-score
Prints a JSON report; exits 0 when there are no problems, 1 otherwise.
"""

import json
import re
import sys
from pathlib import Path, PurePosixPath

REQUIRED_ROLES = ("solution", "test", "example")
DIRECTIVE = re.compile(r"""^\.(read|import)\s+['"]?(\./)?([^'"\s]+)""", re.M)


def check_path(root, role, declared, problems):
    """Return the resolved path, or None after recording why it is unusable."""
    pure = PurePosixPath(declared)
    if pure.is_absolute():
        problems.append({"role": role, "path": declared, "reason": "absolute-path"})
        return None
    if ".." in pure.parts:
        problems.append({"role": role, "path": declared, "reason": "outside-exercise"})
        return None
    resolved = (root / pure).resolve()
    if not resolved.is_relative_to(root):
        problems.append({"role": role, "path": declared, "reason": "outside-exercise"})
        return None
    if not resolved.is_file():
        problems.append({"role": role, "path": declared, "reason": "missing"})
        return None
    return resolved


def validate(exercise):
    root = Path(exercise).resolve()
    problems = []
    config_path = root / ".meta" / "config.json"
    try:
        files = json.loads(config_path.read_text())["files"]
    except (OSError, ValueError, KeyError) as e:
        return {"exercise": str(exercise), "files": {}, "problems": [
            {"role": "config", "path": ".meta/config.json", "reason": f"unreadable: {e}"}]}

    resolved = {}
    for role in REQUIRED_ROLES:
        if not files.get(role):
            problems.append({"role": role, "path": None, "reason": "not-declared"})
    for role, paths in files.items():
        for declared in paths:
            path = check_path(root, role, declared, problems)
            if path is not None:
                resolved.setdefault(role, []).append(str(path.relative_to(root)))

    # Files the test script loads itself, relative to the exercise directory.
    reached = []
    pending = [Path(p) for p in resolved.get("test", [])]
    seen = set()
    while pending:
        script = pending.pop(0)
        if script in seen:
            continue
        seen.add(script)
        for kind, _, target in DIRECTIVE.findall((root / script).read_text()):
            path = check_path(root, f"{kind} in {script}", target, problems)
            if path is None:
                continue
            rel = path.relative_to(root)
            reached.append({"from": str(script), "directive": f".{kind}", "file": str(rel)})
            if kind == "read":
                pending.append(rel)

    return {"exercise": str(exercise), "files": resolved, "reached_by_test": reached,
            "problems": problems}


def main(argv):
    if len(argv) != 2:
        print("usage: python3 tools/course_checks/r08-t038.py <exercise-dir>", file=sys.stderr)
        return 2
    report = validate(argv[1])
    print(json.dumps(report, indent=2))
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
