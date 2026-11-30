# scrabble-score: file roles and how they are found

All paths are relative to `exercises/practice/scrabble-score/`.

## File-role map

| File | Role | Declared in `.meta/config.json`? | Maintained how |
| --- | --- | --- | --- |
| `scrabble-score.sql` | Learner stub (`files.solution`). It holds only the schema comment and must stay unsolved. | yes | by hand |
| `scrabble-score_test.sql` | Test script (`files.test`). `sqlite3 -bail < scrabble-score_test.sql` runs everything. | yes | by hand (shared track pattern) |
| `.meta/example.sql` | Reference solution (`files.example`). It is never shown to learners. | yes | by hand |
| `create_fixture.sql` | Creates the `"scrabble-score"` table and imports `data.csv` into it | no, the test script `.read`s it | by hand |
| `create_test_table.sql` | Creates the `tests` table with uuid, description, `word` and `expected` | no, the test script `.read`s it | **generated** from `.meta/template.create_test_table.j2` by `bin/generate_tests` |
| `data.csv` | One row per test word, with an empty result column | no, `create_fixture.sql` `.import`s it | **generated** from `.meta/template.data.j2` by `bin/generate_tests` |
| `.meta/tests.toml` | Which canonical cases are enabled (11 here) | no | **generated** by `configlet sync` (only `include`/`comment` keys are hand-edited) |
| `.meta/template.*.j2` | Templates for the two generated SQL/CSV files | no | by hand |
| `.docs/instructions.md`, `.docs/introduction.md` | Exercise text | no | synced from problem-specifications |
| `output.json`, `user_output.md` | Written by the test script on every run | no | **runtime output**; never commit them |

Do not edit generated files by hand. To change a test case, change `tests.toml` or the template, then regenerate.

## How the runner finds each file

1. **Test script.** The test runner looks up `files.test` in `.meta/config.json` and runs it from the exercise directory.
2. **Everything else the tests need.** `config.json` never names these files. The test script reaches them by relative path, so the working directory must be the exercise directory:
   - `.read ./create_fixture.sql`, which in turn runs `.import ./data.csv "scrabble-score"`
   - `.read ./scrabble-score.sql`: the learner's solution, i.e. `files.solution`
   - `.read ./create_test_table.sql`
3. **Reference.** `bin/verify-exercises` reads `.files | (.example? + .exemplar?)[0]`, which here is `.meta/example.sql`. It copies that file over `scrabble-score.sql`, runs `bin/verify-exercise-example`, and then restores the stub.
   A wrong `files.example` path therefore breaks track CI. It does not affect learners.

## Validation

```bash
python3 tools/course_checks/r08-t038.py exercises/practice/scrabble-score
```

The command parses the `files` object, not filename patterns. For each declared path, it rejects absolute paths, `..` traversal and symlinks that resolve outside the exercise, and checks that the file exists.
It then follows the test script's `.read`/`.import` directives, so that `create_fixture.sql`, `create_test_table.sql` and `data.csv` are checked too.
It prints a JSON report and exits non-zero if there are any problems.
The real metadata passes. No change to `config.json` was needed.
