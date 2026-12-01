# R08-T049 - Isolated Leap Year Test Runner

## Objective

Implement and verify an isolated SQLite test runner
that preserves original learner files.

## Implementation

- tools/course_checks/r08-t049.py
- docs/maintenance/leap.md
- work/R08-T049/check.py

## Validation results

- Correct reference: 9/9 tests passed.
- Incorrect reference: 5/9 tests passed and rejected.
- Child process failure: correctly detected.
- Zero enabled tests: correctly rejected.
- Zero executed tests: correctly rejected.
- Interrupted execution: handled with exit code 130.
- Temporary directory cleanup: verified.
- Original exercise file hashes: unchanged.
- Combined checker exit code: 0.

## Reproduction

    python3 tools/course_checks/r08-t049.py
    python3 work/R08-T049/check.py

## Evidence

- fixtures/incorrect.sql
- hashes-before.txt
- hashes-after.txt
- test-results.log
- tool-versions.log
- check.py

## Conclusion

The isolated runner successfully validates reference SQL,
detects tested failure conditions and preserves original
exercise files.
