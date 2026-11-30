# Maintenance Guide: `tournament`

This document describes the isolated test runner and tool requirements for `exercises/practice/tournament`.

## Tool Requirements

- **Python 3** (standard library only; verified with Python 3.9+)
- **SQLite CLI (`sqlite3`)** with JSON mode support (`.mode json`)
- **`jq`** and **`bash`** (for track-level scripts such as `bin/verify-exercises` and `bin/verify-exercise-example`)

## Metadata Paths

In `exercises/practice/tournament/.meta/config.json`, the `files` object declares:

- `solution`: `tournament.sql` (the unsolved learner stub — **must remain unmodified**)
- `test`: `tournament_test.sql` (the SQLite test runner script)
- `example`: `.meta/example.sql` (the maintained reference solution)

## Isolated Runner Behavior

`tools/course_checks/r08-t029.py` executes the `tournament` test suite without altering the working tree:

1. Resolves `solution`, `test`, and `example` paths from `exercises/practice/tournament/.meta/config.json`.
2. Computes the SHA-256 hash of `tournament.sql` before and after execution (including on failing or interrupted runs).
3. Copies `exercises/practice/tournament/` (including dotfiles such as `.meta/` and `.docs/`) into a temporary directory.
4. Substitutes `.meta/example.sql` into `tournament.sql` **only inside the temporary copy**.
5. Runs `sqlite3 -bail < tournament_test.sql` in the temporary directory.
6. Verifies:
   - The `sqlite3` child process exits with code `0`.
   - `output.json` exists, contains at least one executed test case (failing on zero-test runs), and every entry has `"status": "pass"`.
   - The temporary directory is cleaned up and `tournament.sql` is unchanged.

## Commands

Run the isolated runner directly:

```bash
python3 tools/course_checks/r08-t029.py
```

Run the full verification suite (real reference, deliberately failing reference, and empty test selection):

```bash
python3 work/R08-T029/check.py
```
