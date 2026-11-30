# R08-T034: pig-latin reference refactor (evidence)

Run from the repository root:

```bash
python3 work/R08-T034/check.py
```

- `check.py` reads the solution, test and example paths from `exercises/practice/pig-latin/.meta/config.json`. It copies the exercise into a temporary directory, puts the reference into the solution file of that copy, and runs `sqlite3 -bail < pig-latin_test.sql` there. It then requires every `output.json` entry to be `pass`, with exactly as many cases as `tests.toml` enables (23).
- Harness controls: the check also proves it rejects a broken solution (non-zero `sqlite3` exit), a run with an empty test table (zero cases) and the unsolved learner stub. The stub passes 0 cases.
- `example.before.sql` is the reference before the refactor. Both versions are run on the 23 test phrases plus 20 extra words. Their outputs must be identical.
- `evidence.json` holds the files from config, the per-case results, the harness-control reasons, the before/after/expected table and the tool versions.

This folder is coursework evidence. Leave it out of any upstream branch.
