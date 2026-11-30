# Maintaining kindergarten-garden

## Mutation check: fixed row width

**Contract.** `diagram` is two rows separated by a newline. A child's cups are at positions `2k+1` and `2k+2` in each row, where `k` is the child's alphabetical index (Alice = 0). Rows can be any even width from 2 to 24 cups, so the second row starts right after the newline.

**Mutant** (`work/R08-T043/inputs/fixed_width.sql`). This is `.meta/example.sql` with one condition changed: the second row's offset is `25` instead of `instr(diagram, char(10))`. That is, the mutant assumes every row is 24 cups wide.

```diff
-          (1 + instr(diagram, char(10))),
-          (2 + instr(diagram, char(10)))
+          (1 + 25),
+          (2 + 25)
```

**Result.** The reference passes 17/17 cases. The mutant passes 12/17: every *full garden* case passes, because the full garden really is 24 cups wide. These five *partial garden* cases reject it:

| Test UUID | Description | Mutant result | Expected |
| --------- | ----------- | ------------- | -------- |
| `1fc316ed-17ab-4fba-88ef-3ae78296b692` | garden with single student | `radishes,clover` | `radishes,clover,grass,grass` |
| `acd19dc1-2200-4317-bc2a-08f021276b40` | different garden with single student | `violets,clover` | `violets,clover,radishes,clover` |
| `c376fcc8-349c-446c-94b0-903947315757` | garden with two students | `clover,grass` | `clover,grass,radishes,clover` |
| `2d620f45-9617-4924-9d27-751c80d17db9` | second student's garden | `clover,clover` | `clover,clover,clover,clover` |
| `57712331-4896-4364-89f8-576421d69c44` | third student's garden | `grass,grass` | `grass,grass,grass,grass` |

**Smallest rejecting input.** `1fc316ed…` ("garden with single student"): diagram `RC⏎GG`, student Alice. This is the smallest garden the specification allows: one child and two cups per row. The mutant reads past the end of the string, `substr` returns `''`, the `CASE` gives `NULL`, and `group_concat` skips it. That leaves only the first row.

**Suite gap.** None. The existing partial-garden cases already reject this mutant, so no new test case is proposed. Without those cases, all 12 full-garden tests would accept a solution that hard-codes the row width.

**Learner hint.** `exercises/practice/kindergarten-garden/.docs/hints.md` explains the mistaken assumption and gives the small diagnostic input, without giving the full solution.

### Other mutants tried

Both of these are also rejected by the existing suite and need no new case:

| Mutation | Cases passed | Example rejecting case |
| -------- | ------------ | ---------------------- |
| second row starts *at* the newline instead of after it | 0/17 | garden with single student |
| one cup per child instead of two (`(unicode(student) - 65) + p`) | 3/17 | garden with two students |

## Running the check

```bash
python3 tools/course_checks/r08-t043.py                                   # reference: 17/17 pass
python3 tools/course_checks/r08-t043.py --reference work/R08-T043/inputs/fixed_width.sql   # mutant: exit 1
python3 tools/course_checks/r08-t043.py --only 1fc316ed-17ab-4fba-88ef-3ae78296b692        # just the smallest case
```

The runner copies the exercise to a temporary directory, replaces `kindergarten-garden.sql` with the reference there, runs `sqlite3 -bail < kindergarten-garden_test.sql`, and requires every `output.json` entry to be `pass`. It never changes the learner files.

Exit codes: 0 pass, 1 assertion failure, 2 no cases ran, 3 sqlite3 error or timeout, 4 configuration error.

Requirements: Python 3.11 or newer, and the `sqlite3` CLI with `.mode json`.
