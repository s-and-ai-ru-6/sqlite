# R08-T038: scrabble-score file metadata (evidence)

Run from the repository root:

```bash
python3 work/R08-T038/check.py
```

- **Suite.** The check runs the exercise's own test script against the reference, in a temporary copy of the exercise with the paths from `.meta/config.json`. All 11 enabled cases must be `pass` in `output.json`.
- **Harness controls.** The check rejects a broken solution, a zero-test run and the unsolved stub.
- **Real metadata.** `tools/course_checks/r08-t038.py` must pass on the real metadata. It must also follow the test script to `create_fixture.sql`, `create_test_table.sql`, `data.csv` and the solution file.
- **Broken fixtures.** These are built in temporary copies; the working tree is never changed. Each one must fail with exactly one problem, for the intended reason:
  - **missing-reference:** `.meta/example.sql` is deleted, so the expected reason is `missing`.
  - **missing-test:** `scrabble-score_test.sql` is deleted, so the expected reason is `missing`.
  - **outside-exercise:** `files.example` points to `../pig-latin/.meta/example.sql`, a file that exists, so the expected reason is `outside-exercise`.
- **Doc.** `docs/maintenance/scrabble-score.md` must name the real stub, test, reference and generated files.
- `evidence.json` holds the reports and the tool versions.

This folder is coursework evidence. Leave it out of any upstream branch.
