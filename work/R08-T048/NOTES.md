# R08-T048 - Resistor Color Duo Metadata Validation

## Objective

Document exercise file responsibilities and validate
metadata paths using an automated Python checker.

## Implementation

- Added docs/maintenance/resistor-color-duo.md.
- Added tools/course_checks/r08-t048.py.
- Created three invalid metadata fixtures.
- Added an automated checker for metadata and reference tests.

## Validation results

- Valid metadata: all four declared files verified.
- Missing reference file: correctly rejected.
- Missing test file: correctly rejected.
- Outside exercise path: correctly rejected.
- Reference SQL tests: 6/6 passed.
- Original learner solution remained unchanged.
- Combined checker exit code: 0.

## Reproduction

Run from the repository root:

    python3 tools/course_checks/r08-t048.py
    python3 work/R08-T048/check.py

## Isolation

Reference tests run inside a temporary directory.
The original learner solution and metadata remain unchanged.

## Evidence

- fixtures/missing-reference.json
- fixtures/missing-test.json
- fixtures/outside-exercise.json
- check.py
- test-results.log
- tool-versions.log

## Conclusion

The validator accepts valid metadata and rejects missing
files and unsafe paths with a non-zero exit code.
