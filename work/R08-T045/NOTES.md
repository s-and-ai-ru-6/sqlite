# R08-T045 - Isogram Complexity Study

## Objective

Analyze reference SQL correctness and performance
across three different input sizes.

## Validation

- Canonical reference tests: 14/14 passed.
- Input sizes: 64, 256 and 1024 characters.
- Seven timed repetitions per input category.
- Total timed measurements: 42.
- All benchmark correctness assertions passed.
- Original learner solution unchanged.

## Median execution times

| Size | Isogram (ms) | Non-isogram (ms) |
| --- | ---: | ---: |
| 64 | 0.297061 | 0.289159 |
| 256 | 0.563717 | 0.549447 |
| 1024 | 3.742491 | 3.736421 |

## Complexity

The recursive CTE generates n + 1 rows.
Repeated character scanning may introduce quadratic work.
Grouping and distinct operations add processing costs.

Measured timings do not prove an exact Big-O bound.

## Reproduction

    python3 work/R08-T045/check.py
    python3 work/R08-T045/benchmark.py

## Evidence

- benchmark.py
- benchmark-inputs.json
- benchmark-raw.csv
- benchmark-summary.csv
- benchmark-results.log
- check.py
- test-results.log
- tool-versions.log

## Conclusion

The maintained reference passed all canonical tests
and benchmark correctness assertions.

Execution time increased with input length.
No algorithmic optimization or speedup is claimed.
