# Maintenance Guide: `flatten-array`

This document records the mutation-driven regression check for `exercises/practice/flatten-array`.

## Reference vs. Deliberate Mutant

The maintained reference implementation in `exercises/practice/flatten-array/.meta/example.sql` passes all 11 enabled test cases (the original implementation is correct and not buggy).

To verify that the test suite catches a missing `null`-exclusion filter, `work/R08-T033/check.py` constructs a deliberate mutant in an isolated temporary copy by removing `AND j.value NOTNULL` from the `WHERE` clause:

- **Original condition**: `WHERE j.type <> 'array' AND j.value NOTNULL`
- **Mutant condition**: `WHERE j.type <> 'array'`

## Rejecting Test Cases

Running both the original and the mutant against identical inputs in `create_test_table.sql`:

- **Smallest rejecting test ID**: `0705a8e5-dc86-4cec-8909-150c5e54fa9c`
  - **Description**: `null values are omitted from the final result`
  - **Input (`array`)**: `'[1,2,null]'`
  - **Expected (`result`)**: `'[1,2]'`
  - **Mutant actual (`result`)**: `'[1,2,null]'` (`status: "fail"`)
- **Additional rejecting test IDs**: `bc72da10-5f55-4ada-baf3-50e4da02ec8e`, `6991836d-0d9b-4703-80a0-3f1f23eb5981`, `dc90a09c-5376-449c-a7b3-c2d20d540069`, `51f5d9af-8f7f-4fb5-a156-69e8282cb275` (all 6 non-null cases still pass under the mutant).
- **Minimal diagnostic input** (per specification): `[null]` -> `[]` (mutant produces `[null]`).

## Reproducible Verification

```bash
python3 work/R08-T033/check.py
```

This runs both the original `.meta/example.sql` (asserting 11/11 `"pass"`) and the deliberate mutant (asserting `0705a8e5-dc86-4cec-8909-150c5e54fa9c` fails) in separate temporary copies without modifying `flatten-array.sql`.
