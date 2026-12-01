# Leap Year - Isolated Test Runner

## Purpose

Execute the maintained reference implementation without
modifying the original learner solution or exercise files.

## Usage

From the repository root:

    python3 tools/course_checks/r08-t049.py

## Execution workflow

1. Read exercise metadata and canonical test configuration.
2. Create a temporary directory.
3. Copy the exercise into the temporary directory.
4. Replace only the copied learner solution with the reference.
5. Execute SQLite tests.
6. Parse output.json and validate test results.
7. Remove the temporary directory.

## Failure handling

The runner rejects:

- Failed test assertions.
- Non-zero SQLite process exit codes.
- Zero enabled tests.
- Zero executed tests.
- Missing or invalid JSON results.
- Unexpected test counts.

## Exit codes

- 0: Successful validation.
- 1: Validation or execution failure.
- 130: Interrupted execution.

## Automated verification

    python3 work/R08-T049/check.py

The checker verifies successful execution, incorrect
reference rejection, child process failure, zero-test
conditions, interruption handling and directory cleanup.

SHA-256 hashes verify that original exercise files remain
unchanged throughout the automated checks.

## Limitations

Cleanup is verified for normal execution, handled failures
and SIGINT interruption. Forced termination using SIGKILL
cannot guarantee cleanup.
