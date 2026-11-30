# R08-T037: SQLite hint for house (evidence)

Run from the repository root:

```bash
python3 work/R08-T037/check.py
```

- **Suite.** The check runs the exercise's own test script against the reference, in a temporary copy of the exercise with the paths from `.meta/config.json`. All 14 enabled cases must be `pass` in `output.json`.
- **Harness controls.** The check rejects a broken solution, a zero-test run and the unsolved stub.
- **Hint examples.** The check pulls both micro-examples out of `exercises/practice/house/.docs/hints.md` and runs them with `sqlite3`. Each output must equal the expected output printed in the hint, and the two must differ.
- **Relevance.** The reference builds each verse with `GROUP_CONCAT … OVER (ORDER BY idx DESC …)`, then joins verses with a plain `GROUP_CONCAT(verse, CHAR(10))` that has no `ORDER BY`. In a scratch copy, the check changes only the order in which the verses are stored. "multiple verses" and "full rhyme" then fail, which shows the reference depends on row order exactly as the hint warns.
- `evidence.json` holds the results, the example outputs, the flipped-order failures and the tool versions.

This folder is coursework evidence. Leave it out of any upstream branch.
