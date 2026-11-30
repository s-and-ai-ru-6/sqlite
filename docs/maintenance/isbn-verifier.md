# isbn-verifier: cost of the reference implementation

This note covers `exercises/practice/isbn-verifier/.meta/example.sql`: how much work it does, and the limits of that conclusion.

## Input size

An ISBN-10 has a fixed size: exactly 10 symbols (9 digits and a check character) plus, in the test data, at most 3 dashes. Making a single ISBN longer only produces invalid input, so a "large ISBN" benchmark would measure nothing useful.
The size that grows is therefore the **number of rows** in the `isbn-verifier` table.

## What the reference does per row

| Statement | Rows it touches | Work per row |
| --- | --- | --- |
| 1. `UPDATE … SET result = FALSE WHERE GLOB(…) = 0` | every row | one `REPLACE` to drop dashes, one `GLOB` against a 10-character pattern |
| 2. `UPDATE … SET result = (… ) % 11 = 0 WHERE result ISNULL` | rows that passed the `GLOB` (still `NULL`) | 11 `REPLACE` + 11 `SUBSTRING` calls on a string of at most 13 characters, 10 multiplications, one `IIF`, one modulo |

Every per-row operation works on a bounded string, so each row costs a constant amount. The whole reference is **O(n) in the number of rows**, with no sorting, joins or indexes.
Statement 2 repeats `REPLACE(isbn, '-', '')` eleven times instead of computing it once. That is a constant factor, not a change in growth.

## Measurements

These are SQLite's own "Virtual Machine Steps" counters (from `.stats on`) for each statement. They count the bytecode operations executed, so they don't depend on timer noise.
The ISBNs were valid, randomly generated (seed 35), and half of them used dashes. Each one was checked against an independent Python implementation of the formula before any timing was used.
Timings are medians of 5 runs: **update** is the time inside the two `UPDATE` statements (`.timer`). **process** is the whole `sqlite3` run, including startup and the CSV import.

| Rows | VM steps (stmt 1 + stmt 2) | Steps per row | Update median | Process median |
| ---: | ---: | ---: | ---: | ---: |
| 1,000 | 5,012 + 62,970 | 67.98 | 2.4 ms | 11.4 ms |
| 10,000 | 50,012 + 629,128 | 67.91 | 23.0 ms | 43.7 ms |
| 100,000 | 500,012 + 6,290,936 | 67.91 | 224.9 ms | 357.5 ms |

Starting `sqlite3` alone (`SELECT 1`) takes a median of 6.9 ms.
The step count grows exactly linearly: statement 1 costs 5 steps per row plus 12 fixed, and statement 2 about 63 steps per row. The update time grows by ×10 for each ×10 in rows.
At 1,000 rows, most of the process time is startup and import, not the algorithm.
The figures are the ones saved in `work/R08-T035/evidence.json`, from SQLite 3.53.4 and Python 3.14 on an Apple-silicon Mac.

## Limits of this conclusion

- Absolute times depend on the machine and SQLite build. The step counts and the linear shape are the portable result.
- Only valid ISBNs were timed. An invalid row that `GLOB` rejects skips statement 2, so it costs less (5 steps instead of about 68).
- The `GLOB` in statement 1 does not limit the number of dashes, because they are removed first. A string with thousands of dashes would make `REPLACE` proportionally slower. Such strings are outside the exercise's domain.
- No faster version is claimed. Computing the dash-free string once would remove repeated `REPLACE` calls, but that was not measured here.

## Reproduce

```bash
python3 work/R08-T035/check.py
```

The check first runs the exercise's own test script against the reference in a temporary copy of the exercise, and requires all 21 enabled cases to pass. It then prints the table above and writes the raw numbers to `work/R08-T035/evidence.json`.
