import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/resistor-color-duo"


def validate(exercise, config):
    exercise = exercise.resolve()
    data = json.loads(config.read_text())
    files = data.get("files")

    if not isinstance(files, dict):
        raise ValueError("Missing or invalid files object")

    for role in ("solution", "test", "example", "editor"):
        if role not in files:
            raise ValueError(f"Missing role: {role}")

    count = 0

    for role, entries in files.items():
        if not isinstance(entries, list) or not entries:
            raise ValueError(f"Invalid file list: {role}")

        for entry in entries:
            if not isinstance(entry, str) or not entry.strip():
                raise ValueError(f"Invalid path: {role}")

            relative = Path(entry)

            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(f"Unsafe path ({role}): {entry}")

            target = (exercise / relative).resolve()

            if not target.is_relative_to(exercise):
                raise ValueError(f"Outside exercise ({role}): {entry}")

            if not target.is_file():
                raise ValueError(f"Missing file ({role}): {entry}")

            print(f"PASS: {role} -> {entry}")
            count += 1

    print(f"Metadata validation passed: {count} files")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exercise", type=Path, default=EXERCISE)
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()

    config = args.config or args.exercise / ".meta/config.json"

    try:
        validate(args.exercise, config)
    except (ValueError, OSError, RuntimeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
