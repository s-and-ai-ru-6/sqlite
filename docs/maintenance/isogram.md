# Isogram - Reference Complexity Study

## Input size

Input size n is the number of characters in a phrase.

Spaces and hyphens may repeat without invalidating an
isogram. These characters allow longer valid inputs
despite the fixed number of distinct ASCII letters.

## Reference algorithm

The implementation uses:

- Recursive CTE to enumerate characters.
- SUBSTR to extract individual characters.
- LOWER to normalize ASCII letters.
- DISTINCT to identify unique letters.
- GROUP BY and COUNT to compare letter counts.

## Complexity analysis

The recursive CTE generates n + 1 rows.

Repeated LENGTH and positional SUBSTR operations
may perform quadratic character-scanning work.

Carrying the full phrase through recursive rows
can introduce additional memory and copying costs.

DISTINCT and GROUP BY introduce further processing
costs depending on the SQLite execution plan.

The measured results do not establish an exact
asymptotic complexity bound.

## Benchmark methodology

- Input sizes: 64, 256 and 1024 characters.
- One isogram and one non-isogram per size.
- Seven timed repetitions per input.
- Total timed measurements: 42.
- Correctness asserted before timing.
- Median execution time reported in milliseconds.
- Independent Python correctness calculation.
- Fresh in-memory SQLite database for each execution.

## Measured results

| Characters | Isogram median (ms) | Non-isogram median (ms) |
| --- | ---: | ---: |
| 64 | 0.297061 | 0.289159 |
| 256 | 0.563717 | 0.549447 |
| 1024 | 3.742491 | 3.736421 |

## Interpretation

Execution time increases as the input becomes longer.
Both input categories exhibit similar scaling.

The observations are consistent with increasing
character-scanning costs but do not prove quadratic
runtime or establish a universal performance bound.

## Timing boundaries

Database creation and input insertion are excluded.
External SQLite process startup is excluded.

SQL parsing, compilation and execution are included.
Result verification occurs outside the timed interval.

## Environment

- Python 3.14.2
- Python SQLite runtime 3.45.1
- SQLite CLI 3.53.4
- GitHub Codespaces

## Limitations

The inputs are synthetic ASCII phrases.
Results depend on hardware, SQLite version and load.
Only three input sizes were measured.
No speedup or optimization is claimed.
The benchmark does not establish correctness for every
possible phrase outside the tested input cases.

## Reproduction

From the repository root:

    python3 work/R08-T045/check.py
    python3 work/R08-T045/benchmark.py

The original learner solution remains unchanged.
