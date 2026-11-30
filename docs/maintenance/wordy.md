# Maintenance Guide: `wordy`

This document maps the maintained files, generated artifacts, and validation workflow for `exercises/practice/wordy`.

## File-Role Map

All paths below are relative to `exercises/practice/wordy/` unless noted otherwise.

| Path | Role | Maintained / Generated | Notes |
| :--- | :--- | :--- | :--- |
| `wordy.sql` | Learner stub | Maintained | Starter file containing only the `wordy` table schema comment and task prompt. **Must remain unsolved** in the repository. |
| `.meta/example.sql` | Reference solution | Maintained | Complete SQLite solution used by maintainers and CI to verify all tests pass. |
| `wordy_test.sql` | Test runner script | Maintained | Main SQLite test script executed by `sqlite3 -bail < wordy_test.sql`. |
| `create_fixture.sql` | Fixture setup | Maintained | Creates the `wordy` table and imports `./data.csv`, resetting `result` and `error` to `NULL`. |
| `.meta/config.json` | Exercise metadata | Maintained | Declares `files.solution` (`wordy.sql`), `files.test` (`wordy_test.sql`), and `files.example` (`.meta/example.sql`), plus `authors`, `blurb`, and `source`. |
| `.docs/instructions.md` | Exercise instructions | Maintained | Problem specification and iteration examples displayed to learners. |
| `.meta/template.create_test_table.j2` | Test table template | Maintained (source) | Jinja2 template used by `bin/generate_tests` to generate `create_test_table.sql`. |
| `.meta/template.data.j2` | Input CSV template | Maintained (source) | Jinja2 template used by `bin/generate_tests` to generate `data.csv`. |
| `.meta/tests.toml` | Canonical test manifest | Auto-generated (`configlet sync`) | Lists the 27 enabled test case UUIDs and `description`s. Regenerated via `configlet sync` (recreating `description` and `reimplements` pairs while preserving other keys). |
| `create_test_table.sql` | Test cases SQL | **Generated artifact** | Generated from `.meta/template.create_test_table.j2`, `.meta/tests.toml`, and `problem-specifications`. Do not hand-edit. |
| `data.csv` | Input data CSV | **Generated artifact** | Generated from `.meta/template.data.j2` and `problem-specifications`. Do not hand-edit. |
| `output.json` | Test results JSON | Runtime artifact (untracked) | Written by `wordy_test.sql` during test execution; used by the test runner to verify `"status": "pass"` for every case. |
| `user_output.md` | Learner debug output | Runtime artifact (untracked) | Captures any `SELECT` output produced while `wordy.sql` runs. |

## How the Test Runner Locates Files

1. **Locating `.meta/example.sql`**:
   - `bin/verify-exercises` inspects `exercises/practice/wordy/.meta/config.json` with `jq`:
     ```bash
     jq -r '.files | (.example? + .exemplar?)[0]' .meta/config.json
     ```
   - This resolves `.meta/example.sql` relative to `exercises/practice/wordy/`.
   - `bin/verify-exercises` temporarily backs up `wordy.sql`, copies `.meta/example.sql` over `wordy.sql`, and delegates execution to `bin/verify-exercise-example`.

2. **Locating `create_test_table.sql` and running tests**:
   - `bin/verify-exercise-example` changes directory into `exercises/practice/wordy/` and runs:
     ```bash
     sqlite3 '' --init "wordy_test.sql" -bail '.exit'
     ```
     (Equivalent to running `sqlite3 -bail < wordy_test.sql` inside `exercises/practice/wordy/`.)
   - `wordy_test.sql` loads files relative to the exercise working directory:
     1. `.read ./create_fixture.sql` (which imports `./data.csv` into `wordy`)
     2. `.read ./wordy.sql` (the learner stub, or the substituted `.meta/example.sql` during verification)
     3. `.read ./create_test_table.sql` (creates and populates the `tests` table with all 27 cases)
   - Finally, `wordy_test.sql` updates `tests.status` to `'pass'` where `wordy` matches `tests`, writes `./output.json`, and prints a summary table.

## Reproducible Validation

1. **Validate metadata paths and invalid-fixture handling**:
   ```bash
   python3 tools/course_checks/r08-t028.py
   ```
   This verifies every path in `exercises/practice/wordy/.meta/config.json` resolves inside `exercises/practice/wordy/` without parent traversal, confirms every declared file exists, and verifies that `missing-reference`, `missing-test`, and `outside-exercise` fixtures fail for their intended reasons.

2. **Run full isolated verification against `.meta/example.sql`**:
   ```bash
   python3 work/R08-T028/check.py
   ```
   This copies `exercises/practice/wordy/` (including dotfiles) into a temporary directory, substitutes `.meta/example.sql` into `wordy.sql` only in that copy, runs `sqlite3 -bail < wordy_test.sql`, asserts `output.json` has all 27 cases with `"status": "pass"`, and leaves the working tree untouched.
