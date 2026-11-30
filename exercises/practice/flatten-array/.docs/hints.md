# Hints

## Contract & Common Pitfall

Flattening a nested JSON array in SQLite requires **two** filtering steps, not one:

1. **Unnest array containers**: Ignore `'array'` container nodes so only scalar elements remain.
2. **Exclude `null` values**: Elements whose value is JSON `null` must be omitted from the final flattened array, even when they appear inside nested sub-arrays or when every element is `null`.

If you only filter out `'array'` nodes without also excluding `null` values, SQLite's `JSON_GROUP_ARRAY(...)` will keep `null` in the output array.

## Small Diagnostic Input

Test your query mentally or in SQLite on a minimal input containing `null`:

- Input: `[1,2,null]`
- Expected `result`: `[1,2]`
- Buggy output if `null` is not filtered out: `[1,2,null]`

For the all-null boundary, `[null]` should produce `[]`.
