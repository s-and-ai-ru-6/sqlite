# Word-count test generation

## Source and maintained files

The canonical case source is
`exercism/problem-specifications/exercises/word-count/canonical-data.json`.
For this track, `.meta/tests.toml` is the maintained filter: it enables UUIDs,
disables cases, and records reimplemented cases.

Maintained inputs and templates:

- `exercises/practice/word-count/.meta/tests.toml`
- `exercises/practice/word-count/.meta/template.create_test_table.j2`
- `exercises/practice/word-count/.meta/template.data.j2`
- `exercises/practice/word-count/.meta/config.json`

Generated outputs:

- `exercises/practice/word-count/create_test_table.sql`
- `exercises/practice/word-count/data.csv`

## Reproduction command

The real track entry point is `bin/generate_tests`. It reads problem
specifications from:

`~/.cache/exercism/configlet/problem-specifications`

Run:

```sh
python3.12 bin/generate_tests exercises/practice/word-count
```

This generator has no per-exercise Jinja template named under `bin/`; the
word-count templates are in `.meta/`.

## Selected case mapping

The issue's malformed `:1}` text is not a real UUID or description. The actual
apostrophe-focused entries in `tests.toml` and canonical data are:

| UUID | `tests.toml` role | Description | Canonical input | Expected JSON |
| --- | --- | --- | --- | --- |
| `4185a902-bdb0-4074-864c-f416e42a0f19` | disabled | with apostrophes | `"First: don't laugh. Then: don't cry. You're getting it."` | `{"first":1,"don't":2,"laugh":1,"then":1,"cry":1,"you're":1,"getting":1,"it":1}` |
| `4ff6c7d7-fcfc-43ef-b8e7-34ff1837a2d3` | reimplementation, enabled | with apostrophes | `"First: don't laugh. Then: don't cry. You're getting it."` | `{"first":1,"don't":2,"laugh":1,"then":1,"cry":1,"you're":1,"getting":1,"it":1}` |
| `be72af2b-8afe-4337-b151-b297202e4a7b` | enabled | with quotations | `"Joe can't tell between 'large' and large."` | `{"joe":1,"can't":1,"tell":1,"between":1,"large":2,"and":1}` |
| `6d00f1db-901c-4bec-9829-d20eb3044557` | enabled | quotation for word with apostrophe | `"can, can't, 'can't'"` | `{"can":1,"can't":2}` |

`4185a902...` is disabled but `4ff6c7d7...` is the enabled replacement that
reimplements it. The generator excludes the original because it has
`include = false`, and includes the replacement because `reimplements` does not
mark a case itself as a duplicate.

## Reproducibility check

Run:

```sh
python3.12 tools/course_checks/r08-t052.py
```

The reusable check creates two fresh copies, runs the real generator in each,
and compares `create_test_table.sql` and `data.csv`. No case-dropping or
hand-edited generated output is allowed.
