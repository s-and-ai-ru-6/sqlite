# Maintaining acronym

## Generated files and hand-written files

| File | Source |
| ---- | ------ |
| `create_test_table.sql` | **generated** from `.meta/template.create_test_table.j2` |
| `data.csv` | **generated** from `.meta/template.data.j2` |
| `acronym_test.sql` | written by hand: it reads `create_test_table.sql` and compares results |
| `create_fixture.sql`, `acronym.sql` (stub), `.meta/example.sql` | written by hand |
| `.meta/tests.toml` | kept in sync with problem-specifications by `configlet sync` |

acronym has no exercise-specific generator. The track-wide script `bin/generate_tests` renders the two templates above. To change a test case, change `tests.toml` or problem-specifications, then regenerate. Do not edit `create_test_table.sql` or `data.csv` by hand.

## Regenerating

```bash
bin/fetch-configlet
bin/configlet sync --tests --exercise acronym   # updates .meta/tests.toml; fetches problem-specifications into the cache
pip install jinja2
bin/generate_tests acronym                      # run from the repository root
```

Inputs to `bin/generate_tests`:

- `~/.cache/exercism/configlet/problem-specifications/exercises/acronym/canonical-data.json` (or the same path under `$XDG_CACHE_HOME`)
- `exercises/practice/acronym/.meta/tests.toml`: chooses which canonical cases are generated
- `exercises/practice/acronym/.meta/template.*.j2` and `.meta/config.json`

Running the generator twice gives byte-identical output. Its header contains a `# generated on <timestamp>` line, but the acronym templates never print that header, so the generated files contain no timestamp.

## How tests.toml keys reach the generated tests

The header of `tests.toml` lists the rules `configlet sync` follows. This is what each rule means for the generated tests:

| `tests.toml` rule | Effect on `create_test_table.sql` / `data.csv` |
| ----------------- | --------------------------------------------- |
| Recreate every `description` key/value pair | The `description` column comes from `canonical-data.json`. It matches `tests.toml` because `configlet sync` copies the same text into it. |
| Recreate every `reimplements` key/value pair | `bin/generate_tests` leaves out every case that a newer, included case `reimplements`. acronym has none today, so all 9 cases are generated. |
| Preserve any other key/value pair | `include = false` leaves a case out; `comment` changes nothing. acronym has neither today. |

## Case-to-output mapping

Each case becomes one row in `tests` (in `create_test_table.sql`) and one input line in `data.csv`:

| UUID | description | phrase | expected |
| ---- | ----------- | ------ | -------- |
| 1e22cceb-c5e4-4562-9afe-aef07ad1eaf4 | basic | Portable Network Graphics | PNG |
| 79ae3889-a5c0-4b01-baf0-232d31180c08 | lowercase words | Ruby on Rails | ROR |
| ec7000a7-3931-4a17-890e-33ca2073a548 | punctuation | First In, First Out | FIFO |
| 32dd261c-0c92-469a-9c5c-b192e94a63b0 | all caps word | GNU Image Manipulation Program | GIMP |
| ae2ac9fa-a606-4d05-8244-3bcc4659c1d4 | punctuation without whitespace | Complementary metal-oxide semiconductor | CMOS |
| 0e4b1e7c-1a6d-48fb-81a7-bf65eb9e69f9 | very long abbreviation | Rolling On The Floor Laughing So Hard That My Dogs Came Over And Licked Me | ROTFLSHTMDCOALM |
| 6a078f49-c68d-4b7b-89af-33a1a98c28cc | consecutive delimiters | Something - I made up from thin air | SIMUFTA |
| 5118b4b1-4572-434c-8d57-5b762e57973e | apostrophes | Halley's Comet | HC |
| adc12eab-ec2d-414f-b48c-66a4fc06cdef | underscore emphasis | The Road \_Not\_ Taken | TRNT |

## Checking

```bash
python3 tools/course_checks/r08-t042.py --python <python-with-jinja2> --specs <problem-specifications>
```

The check does the following:

- regenerates the files in two separate temporary trees and requires them to match each other and the committed files;
- confirms that every case `tests.toml` enables is present;
- runs `.meta/example.sql` against `acronym_test.sql` in a temporary copy and requires all 9 cases to be `pass` in `output.json`.

It never writes to the working tree.

Exit codes: 0 pass, 1 assertion failure or difference found, 2 no cases ran, 3 generator or sqlite3 failed, 4 configuration error. Run `test` or `regen` alone to do only that half. `--only UUID ...` limits the cases, and `--reference PATH` tests another implementation.
