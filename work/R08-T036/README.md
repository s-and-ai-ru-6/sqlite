# R08-T036: two approaches to square-root (evidence)

Run from the repository root:

```bash
python3 work/R08-T036/check.py
```

- `alternative.sql` is a full binary-search solution: an interval `[lo, hi]` that halves each step, using only multiplication and comparison. The reference in `.meta/example.sql` uses Newton iteration instead: a single guess, updated by division. This full listing stays here; the hint in `.docs/hints.md` only describes the approaches.
- The check runs both through the exercise's own test script (`sqlite3 -bail < square-root_test.sql`), each in a temporary copy of the exercise with the paths from `.meta/config.json`. All 6 enabled cases must be `pass` for each.
- Harness controls: the check rejects a broken solution, a zero-test run and the unsolved stub.
- Both approaches must give the same correct root for every perfect square from 1 to 3000², and for five large ones, up to 3037000499².
- The check recomputes the traces for radicand 196, the row-count table and the non-square example (8) in `hints.md`, and compares them with the published text.
- `evidence.json` holds the per-case results, the traces, the row counts and the tool versions.

This folder is coursework evidence. Leave it out of any upstream branch.
