# R08-T035: isbn-verifier cost study (evidence)

Run from the repository root:

```bash
python3 work/R08-T035/check.py
```

- **Correctness first.** The check copies the exercise to a temporary directory, using the files named in `.meta/config.json`, and puts the reference into the solution file of that copy. It then runs `sqlite3 -bail < isbn-verifier_test.sql` and requires all 21 enabled cases to be `pass` in `output.json`.
- **Harness controls.** The check proves it rejects a broken solution (non-zero exit), an empty test table (zero cases) and the unsolved stub.
- **Operation counts.** SQLite's "Virtual Machine Steps" are recorded per statement. They are reported for one row of each kind and for 1k, 10k and 100k valid rows. The check fails if the steps per row are not constant across sizes.
- **Timing.** Each size runs 5 times and the medians are reported. Time inside the two `UPDATE` statements is kept separate from the whole process time (startup and CSV import).
- **Oracle.** Before timing, every generated ISBN is checked against a Python oracle, and the reference's result for it is asserted.
- `evidence.json` holds the raw samples and tool versions. The step counts are deterministic. Times change a little from run to run, and the table in `docs/maintenance/isbn-verifier.md` comes from one such run.

This folder is coursework evidence. Leave it out of any upstream branch.
