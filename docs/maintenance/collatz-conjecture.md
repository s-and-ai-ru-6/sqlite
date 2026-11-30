# Maintaining collatz-conjecture

## Checking the reference solution

To test the maintained reference (`.meta/example.sql`) against the exercise's tests, run this from the repository root:

```bash
python3 tools/course_checks/r08-t039.py
```

The runner never changes the learner files in `exercises/practice/collatz-conjecture/`. Instead it:

1. reads the solution, test and example paths from `.meta/config.json`;
2. copies the whole exercise directory, dotfiles included, into a temporary directory;
3. in that copy only, overwrites `collatz-conjecture.sql` with `.meta/example.sql`;
4. runs `sqlite3 -bail < collatz-conjecture_test.sql` inside the copy;
5. reads `output.json` and requires every case to have `"status": "pass"`. A wrong answer does not make sqlite3 exit with an error, so its exit status alone proves nothing;
6. checks that the number of cases run equals the number of enabled cases in `.meta/tests.toml` (currently 4; the four error cases are `include = false`);
7. deletes the temporary copy, even after a failure, a timeout or Ctrl-C.

| Exit | Meaning |
| ---- | ------- |
| 0 | every case passed |
| 1 | a case failed, or fewer cases ran than `tests.toml` enables |
| 2 | no cases ran |
| 3 | sqlite3 failed, timed out, or wrote no valid `output.json` |
| 4 | usage or configuration error |

Useful options:

- `--reference PATH`: test a different implementation, such as a draft fix or the learner stub (the stub should fail with exit 1).
- `--only UUID ...`: run only these cases from `tests.toml`. `--only` with no UUIDs runs nothing and exits 2.
- `--timeout SECONDS`: stop sqlite3 after this many seconds (default 120).
- `--json`: print a machine-readable summary.

## Requirements

- Python 3.11 or newer (it uses `tomllib`)
- the `sqlite3` command-line tool with JSON output mode (`.mode json`, available since SQLite 3.33)

You do not need `jq` or `configlet` for this runner.
