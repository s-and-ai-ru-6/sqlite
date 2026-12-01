# R08-T047 - SQLite-specific guidance for Series

## Objective

Explain the difference between UNION and UNION ALL
using standalone SQLite examples relevant to Series.

## Findings

The reference implementation uses UNION ALL
inside a recursive common table expression.

UNION ALL preserves duplicate rows.
UNION removes identical rows.

Series must preserve repeated contiguous slices.
UNION compares complete rows, not individual columns.

## Changes

Added SQLite-specific guidance to .docs/hints.md.

Created two executable SQL micro-examples with
expected and actual output files.

Implemented a Python automated checker that reads
metadata, copies the exercise into a temporary directory,
runs the maintained reference and verifies JSON results.

## Reproduce

From the repository root, run:

    python3 work/R08-T047/check.py

## Validation

- Both SQL micro-examples passed.
- All 11 reference test cases passed.
- Original learner solution remained unchanged.
- Checker returned exit code 0.

## Evidence

- union-all.sql
- union.sql
- Expected and actual output files
- check.py
- test-results.log
- tool-versions.log

## Reference

https://www.sqlite.org/lang_select.html#compound_select_statements
