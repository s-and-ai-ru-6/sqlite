# `grade-school` Maintenance File Map

## Maintained Files

| Role | Path | Purpose |
| --- | --- | --- |
| Metadata | `exercises/practice/grade-school/.meta/config.json` | Declares `files.solution`, `files.test`, and `files.example` |
| Learner stub | `exercises/practice/grade-school/grade-school.sql` | Unsolved starter file edited by learners |
| Test runner | `exercises/practice/grade-school/grade-school_test.sql` | Executes `grade-school.sql` and writes `output.json` |
| Test setup | `exercises/practice/grade-school/create_test_table.sql` | Creates and populates the test input table |
| Reference solution | `exercises/practice/grade-school/.meta/example.sql` | Maintained reference SQLite solution |
| Test cases | `exercises/practice/grade-school/.meta/tests.toml` | Canonical test case selection |

## Generated Artifacts

- `exercises/practice/grade-school/output.json` is generated at test runtime by `grade-school_test.sql` and is not a maintained source file.

## Reproducible Validation

```bash
python3 tools/course_checks/r08-t058.py
python3 work/R08-T058/check.py
```
