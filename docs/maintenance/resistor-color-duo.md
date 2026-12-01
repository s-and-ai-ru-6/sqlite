# Resistor Color Duo - Maintenance Guide

## Exercise purpose

Convert the first two resistor color bands into a numeric value.

## File responsibilities

- resistor-color-duo.sql: Learner solution file.
- resistor-color-duo_test.sql: Automated test cases.
- .meta/example.sql: Maintained reference implementation.
- .meta/config.json: Exercise metadata and file declarations.
- .meta/tests.toml: Canonical test descriptions and inclusion settings.
- data.csv: Input data used by the exercise.
- create_fixture.sql: Creates the exercise fixture.
- test_setup.sql: Prepares the testing environment.
- test_reporter.sql: Produces test results.
- .meta/template.data.j2: Template for generating input data.
- .docs/instructions.md: Learner-facing instructions.

## Metadata validation

From the repository root, run:

    python3 tools/course_checks/r08-t048.py

The validator checks that declared paths:

- Are relative to the exercise directory.
- Do not contain parent-directory traversal.
- Resolve inside the exercise directory.
- Refer to existing files.

## Negative testing

Three invalid metadata fixtures demonstrate rejection of:

- A missing reference implementation.
- A missing test file.
- A path outside the exercise directory.

Valid metadata returns exit code 0.
Invalid metadata returns exit code 1.

## Test coverage

The exercise contains six enabled canonical tests.
The additional-colors test is excluded because this
SQLite implementation does not accept an array of colors.

## Maintenance precautions

Keep metadata paths consistent with actual filenames.
Do not replace the learner solution with the reference.
Run metadata validation after moving or renaming files.
