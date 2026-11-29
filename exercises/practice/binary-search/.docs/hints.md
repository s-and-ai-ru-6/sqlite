# Hints

## General

- Binary search operates on a sorted array by repeatedly dividing the search interval in half.
- If the target value is not present in the array, the `error` column must be populated with `'value not in array'`, and the `result` column must be left `NULL`.
- If the target value is present, set the `result` column to its 0-based index in the original array.

## SQLite-Specific Guidance: Set vs. Duplicate-Preserving Operations (`UNION` vs. `UNION ALL`)

When implementing iterative or recursive search algorithms in SQLite using a Common Table Expression (`WITH RECURSIVE`), you must choose how intermediate row states are accumulated: using `UNION` (set semantics) or `UNION ALL` (multiset / duplicate-preserving semantics).

The reference implementation in this track connects the recursive step using `UNION`:
```sql
WITH RECURSIVE
  rcte (list, target) AS (
    VALUES (...)
    UNION
    SELECT ...
```

### Executable Micro-Examples

#### 1. Set Semantics with `UNION` (Deduplication)
In SQLite, `UNION` compares newly generated rows against all previously generated rows and discards duplicates:

```sql
WITH RECURSIVE seq(val) AS (
  VALUES (1), (1)
  UNION
  SELECT val + 1 FROM seq WHERE val < 3
)
SELECT json_group_array(val) FROM seq;
```

**Expected Output:**
```json
[1,2,3]
```

#### 2. Duplicate-Preserving Semantics with `UNION ALL` (Pitfall)
Using `UNION ALL` preserves every duplicate row generated:

```sql
WITH RECURSIVE seq(val) AS (
  VALUES (1), (1)
  UNION ALL
  SELECT val + 1 FROM seq WHERE val < 3
)
SELECT json_group_array(val) FROM seq;
```

**Expected Output:**
```json
[1,1,2,2,3,3]
```

### Exercise Relevance & Pitfalls
- **Termination and Cycles:** If your recursive binary search subquery encounters a repeated state (for example, if boundaries fail to advance or duplicate elements cause repeated subarray states), `UNION` acts as a safety guard by discarding duplicate states and avoiding infinite recursion loops.
- **Performance Trade-Off:** However, `UNION` requires SQLite to build an internal B-Tree or hash structure to eliminate duplicate rows on every recursive step. If your loop invariant guarantees strictly decreasing subarray bounds, using `UNION ALL` eliminates the deduplication overhead.

For more details on recursive CTE mechanics in SQLite, refer to the official [SQLite Recursive Common Table Expressions Documentation](https://www.sqlite.org/lang_with.html#recursive_common_table_expressions).
