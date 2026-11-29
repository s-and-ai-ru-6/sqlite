# Maintenance: ETL (exercises/practice/etl)

## Task Information
- **Task ID:** R08-T023
- **Student:** Sudhanshu Khetan (2601010435)
- **Task Type:** Mutation-driven regression

## Reference Implementation
The reference implementation is maintained at `exercises/practice/etl/.meta/example.sql`:

```sql
UPDATE etl
SET
  result = (
    SELECT
      json_group_object(LOWER(value), TRIM(path, '$."') + 0)
    FROM
      (
        SELECT
          value,
          path
        FROM
          json_tree(input)
        WHERE
          type = 'text'
        ORDER BY
          value
      )
  );
```

## Deliberate Mutant
A small, deliberate mutation was introduced by omitting numeric coercion on the score extracted from the JSON path:

```diff
--- exercises/practice/etl/.meta/example.sql
+++ exercises/practice/etl/.meta/example_mutant.sql
@@ -5,1 +5,1 @@
-      json_group_object(LOWER(value), TRIM(path, '$."') + 0)
+      json_group_object(LOWER(value), TRIM(path, '$."'))
```

### Rationale and Mistaken Assumption
In the legacy format, scores are object keys (`"1"`, `"2"`, etc.), which are represented as strings in JSON. When transforming to the new schema, scores must become numeric integers rather than text values in the target JSON object. A common mistake is extracting the score string via path trimming without casting/adding `0`, producing JSON with string values (e.g., `{"a":"1"}`) rather than integer values (e.g., `{"a":1}`).

## Rejection Identification
The current test suite (`exercises/practice/etl/etl_test.sql`) successfully catches and rejects this mutant.

- **Rejecting Test UUID:** `78a7a9f9-4490-4a47-8ee9-5a38bb47d28f`
- **Test Description:** `single letter`
- **Input:** `{"1":["A"]}`
- **Expected Result:** `{"a":1}`
- **Mutant Actual Output:** `{"a":"1"}`
- **Test Status:** `fail` (Assertion failure: `json('{"a":"1"}')` != `json('{"a":1}')`)

Since the existing test case `single letter` already represents the smallest input allowed by the problem specification (`{"1":["A"]}`) and rejects the mutant, no additional test cases need to be generated in problem-specifications.

## Additional Analysis
- **Casing Mutant:** Omitting `LOWER(value)` produces `{"A":1}`, which is also rejected by `single letter` (`78a7a9f9-4490-4a47-8ee9-5a38bb47d28f`).
- **Ordering Mutant:** Omitting `ORDER BY value` produces unordered keys, which is rejected by `multiple scores with multiple letters` (`f5c5de0c-301f-4fdd-a0e5-df97d4214f54`).
