#!/usr/bin/env python3
from __future__ import annotations
import json
import sys
from pathlib import Path


def validate_config(exercise_dir: Path, config_path: Path | None = None) -> list[str]:
    exercise_root = exercise_dir.resolve()
    cfg_file = config_path if config_path is not None else exercise_root / ".meta" / "config.json"
    config = json.loads(cfg_file.read_text())
    files_obj = config.get("files")
    if not isinstance(files_obj, dict):
        raise ValueError("config.json missing 'files' object")

    checked: list[str] = []
    for role in ("solution", "test", "example", "editor"):
        entries = files_obj.get(role, [])
        if not isinstance(entries, list):
            raise ValueError(f"'files.{role}' must be a list")
        for rel in entries:
            rel_path = Path(rel)
            if rel_path.is_absolute() or ".." in rel_path.parts:
                raise ValueError(f"Path traversal or absolute path not allowed: {rel}")
            resolved = (exercise_root / rel_path).resolve()
            if not resolved.is_relative_to(exercise_root):
                raise ValueError(f"Path escapes exercise directory: {rel}")
            if not resolved.is_file():
                raise FileNotFoundError(f"Declared {role} file does not exist: {rel}")
            checked.append(f"{role}:{rel}")
    return checked


def main() -> int:
    if len(sys.argv) > 1:
        ex_dir = Path(sys.argv[1])
    else:
        ex_dir = Path(__file__).resolve().parents[2] / "exercises" / "practice" / "grade-school"
    cfg = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    checked = validate_config(ex_dir, cfg)
    print(f"OK: validated {len(checked)} declared file(s) in {ex_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
