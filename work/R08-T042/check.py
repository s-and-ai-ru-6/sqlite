#!/usr/bin/env python3
"""Evidence check for R08-T042: tests tools/course_checks/r08-t042.py.

Usage:
    python3 work/R08-T042/check.py [--python PY] [--specs DIR]

bin/generate_tests needs jinja2 and a problem-specifications checkout. With
no options, the check uses the current interpreter and the configlet cache
when they have them; otherwise it sets them up once under
work/R08-T042/.cache (ignored by git): a venv with jinja2 3.1.6 and
problem-specifications at the pinned commit 58a752d5. --python/--specs (or
R08_PYTHON/R08_SPECS) point it at your own copies instead.

Each scenario runs the tool, asserts its exit status, hashes every file in
exercises/practice/acronym before and after, and checks that the temporary
area is empty afterwards. Exits 1 if any assertion fails.
Writes work/R08-T042/results.json and work/R08-T042/versions.txt.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
TOOL = REPO / "tools/course_checks/r08-t042.py"
EXERCISE = REPO / "exercises/practice/acronym"
INPUTS = HERE / "inputs"
CACHE = HERE / ".cache"
JINJA2_VERSION = "3.1.6"
SPECS_URL = "https://github.com/exercism/problem-specifications.git"
SPECS_COMMIT = "58a752d5d7678acddf1e8b11009319eaec364520"
sys.path.insert(0, str(TOOL.parent))


def tree_hashes() -> dict[str, str]:
    return {str(p.relative_to(EXERCISE)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(EXERCISE.rglob("*")) if p.is_file()}


def has_jinja2(python: str) -> bool:
    try:
        return subprocess.run([python, "-c", "import jinja2"], capture_output=True).returncode == 0
    except OSError:
        return False


def has_specs(specs: str) -> bool:
    return (Path(specs) / "exercises/acronym/canonical-data.json").is_file()


def bootstrap_python() -> str:
    """Create work/R08-T042/.cache/venv with the pinned jinja2 version."""
    venv = CACHE / "venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not has_jinja2(str(python)):
        print(f"setup: creating {venv.relative_to(REPO)} with jinja2=={JINJA2_VERSION}")
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        subprocess.run([str(python), "-m", "pip", "install", "-q", "--disable-pip-version-check",
                        f"jinja2=={JINJA2_VERSION}"], check=True)
    return str(python)


def bootstrap_specs() -> str:
    """Fetch problem-specifications at the pinned commit into work/R08-T042/.cache."""
    specs = CACHE / "problem-specifications"
    if not has_specs(str(specs)):
        print(f"setup: fetching problem-specifications @ {SPECS_COMMIT[:8]} into {specs.relative_to(REPO)}")
        if specs.exists():
            shutil.rmtree(specs)
        specs.mkdir(parents=True)
        git = lambda *a: subprocess.run(["git", "-C", str(specs), *a], check=True, capture_output=True)
        git("init", "-q")
        git("fetch", "-q", "--depth", "1", SPECS_URL, SPECS_COMMIT)
        git("checkout", "-q", "FETCH_HEAD")
    return str(specs)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--python", default=os.getenv("R08_PYTHON"),
                    help="interpreter with jinja2 (default: this one, or a venv made under .cache/)")
    ap.add_argument("--specs", default=os.getenv("R08_SPECS"),
                    help="problem-specifications checkout (default: configlet cache, "
                         "or a pinned copy fetched under .cache/)")
    args = ap.parse_args()

    # Use what is already installed when it works; otherwise set up the
    # prerequisites once under work/R08-T042/.cache (ignored by git).
    if args.python is None:
        args.python = sys.executable if has_jinja2(sys.executable) else bootstrap_python()
    if args.specs is None:
        default = os.path.join(os.getenv("XDG_CACHE_HOME", os.path.expanduser("~/.cache")),
                               "exercism/configlet/problem-specifications")
        args.specs = default if has_specs(default) else bootstrap_specs()
    if not has_jinja2(args.python):
        print(f"error: {args.python} cannot import jinja2", file=sys.stderr)
        return 1
    if not has_specs(args.specs):
        print(f"error: no problem-specifications at {args.specs}", file=sys.stderr)
        return 1
    common = ["--python", args.python, "--specs", args.specs]

    results, all_ok = [], True
    with tempfile.TemporaryDirectory(prefix="r08-t042-check-") as tmp:
        tmp = Path(tmp)
        tmp_root = tmp / "runs"
        tmp_root.mkdir()

        # A copy of the exercise whose committed create_test_table.sql has lost
        # one case by hand; regeneration must notice.
        drifted = tmp / "drifted" / "acronym"
        shutil.copytree(EXERCISE, drifted)
        table = (drifted / "create_test_table.sql").read_text()
        start = table.index("  (\n    'adc12eab")  # the last case: "underscore emphasis"
        table = table[:start].rstrip().rstrip(",") + ";\n"
        (drifted / "create_test_table.sql").write_text(table)

        scenarios = [
            ("regeneration is reproducible and matches the committed files", ["regen"], 0),
            ("reference passes all enabled cases", ["test"], 0),
            ("full run (regen + reference)", ["all"], 0),
            ("learner stub is still unsolved", ["test", "--reference", str(EXERCISE / "acronym.sql")], 1),
            ("mutant reference: '_' not treated as a separator", ["test", "--reference", str(INPUTS / "no_underscore.sql")], 1),
            ("empty test selection", ["test", "--only"], 2),
            ("hand-edited generated file is detected", ["regen", "--source-dir", str(drifted)], 1),
            ("generator failure is reported", ["regen", "--python", "false"], 3),
            ("invalid SQL is reported", ["test", "--reference", str(INPUTS / "syntax_error.sql")], 3),
        ]
        for name, extra, expect in scenarios:
            before = tree_hashes()
            proc = subprocess.run([sys.executable, str(TOOL), "--json", "--tmp-root", str(tmp_root), *common, *extra],
                                  capture_output=True, text=True, timeout=600)
            after = tree_hashes()
            try:
                summary = json.loads(proc.stdout)
            except json.JSONDecodeError:
                summary = None
            checks = {
                "exit status": proc.returncode == expect,
                "learner files unchanged": before == after,
                "temp files cleaned up": not any(tmp_root.iterdir()),
            }
            if expect == 0 and summary and "test" in summary:
                checks["case count is 9"] = summary["test"]["executed"] == 9
            if expect == 0 and summary and "regen" in summary:
                checks["no regeneration differences"] = not summary["regen"]["problems"]
            if name.startswith("mutant") and summary:
                failed = [f["description"] for f in summary["test"]["failed"]]
                checks["'underscore emphasis' rejects the mutant"] = "underscore emphasis" in failed
            ok = all(checks.values())
            all_ok &= ok
            print(f"{'PASS' if ok else 'FAIL'}  {name}  (exit {proc.returncode}, expected {expect})")
            for label, good in checks.items():
                if not good:
                    print(f"        x {label}")
            clean = lambda s: s.replace(str(tmp), "<tmp>").replace(str(REPO) + "/", "").replace(args.specs, "<specs>").replace(args.python, "<python>")
            results.append({
                "scenario": name,
                "args": [clean(x) for x in extra],
                "expected_exit": expect,
                "actual_exit": proc.returncode,
                "checks": checks,
                "tool_summary": json.loads(clean(json.dumps(summary))) if summary else None,
                "ok": ok,
            })

    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")

    def out(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
        except OSError:
            return "unavailable"
    (HERE / "versions.txt").write_text(
        f"python (check) {platform.python_version()}\n"
        f"python (generator) {out([args.python, '--version'])}\n"
        f"jinja2 {out([args.python, '-c', 'import jinja2; print(jinja2.__version__)'])}\n"
        f"sqlite3 {out(['sqlite3', '--version'])}\n"
        f"problem-specifications commit {out(['git', '-C', args.specs, 'rev-parse', 'HEAD'])}\n"
        f"platform {platform.platform()}\n"
    )
    print("all checks passed" if all_ok else "SOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
