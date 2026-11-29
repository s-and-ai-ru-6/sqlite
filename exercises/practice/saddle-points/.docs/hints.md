# Hints

## General

- A saddle point in a matrix is an element that is greater than or equal to every element in its row, and less than or equal to every element in its column.
- Note that coordinates in the expected output are 1-based (`row: 1, column: 1` corresponds to the top-left element).
- If no saddle points exist or if the input matrix is empty, the result should be an empty JSON array: `'[]'`.

## Approaches to Saddle Points in SQLite

When tackling this problem in SQLite, you have two primary architectural approaches to represent matrix elements and evaluate extrema:

### Approach 1: Path-Based Tree Traversal (`JSON_TREE`)
- **Data Representation:** Uses `JSON_TREE(matrix)` to traverse the nested JSON array. Element coordinates are extracted by parsing the path string (`fullkey`, e.g., `$[0][1]`) using SQLite string functions (`SUBSTR`, `INSTR`, `REPLACE`).
- **Extrema Evaluation:** Computes row maxima and column minima using separate grouped Common Table Expressions (`GROUP BY rowkey`, `GROUP BY colkey`) followed by self-joins back to the unnested elements.
- **Trade-Offs:** Compatible with basic SQLite aggregation, but requires multiple CTE definitions, string manipulation, and self-joins that increase query complexity and intermediate table memory.

### Approach 2: Relational Unnesting with Window Functions (`JSON_EACH`)
- **Data Representation:** Unnests the 2D matrix relationally using nested table-valued functions:
  ```sql
  SELECT
    r.key + 1 AS row_idx,
    c.key + 1 AS col_idx,
    c.value AS val
  FROM json_each(matrix) r,
       json_each(r.value) c
  ```
  This immediately yields clean 1-based integer indices `(row_idx, col_idx)` without string parsing.
- **Extrema Evaluation:** Uses SQL window functions in a single pass:
  ```sql
  MAX(c.value) OVER (PARTITION BY r.key) AS row_max,
  MIN(c.value) OVER (PARTITION BY c.key) AS col_min
  ```
  Candidate saddle points are simply those elements where `val = row_max AND val = col_min`.
- **Trade-Offs:** Much more concise, avoids string parsing overhead, and computes row and column extrema in a single pass. Requires SQLite 3.25.0+ for window function support.

## Worked Example

Consider the matrix:
```json
[
  [9, 8, 7],
  [5, 3, 2],
  [6, 6, 7]
]
```

1. **Row Maxima:**
   - Row 1: $\max(9, 8, 7) = 9$ (at column 1)
   - Row 2: $\max(5, 3, 2) = 5$ (at column 1)
   - Row 3: $\max(6, 6, 7) = 7$ (at column 3)
2. **Column Minima:**
   - Column 1: $\min(9, 5, 6) = 5$ (at row 2)
   - Column 2: $\min(8, 3, 6) = 3$ (at row 2)
   - Column 3: $\min(7, 2, 7) = 2$ (at row 2)
3. **Saddle Point Check:**
   - Element at (row 2, column 1) has value $5$. It equals row 2's maximum ($5$) and column 1's minimum ($5$).
   - Output: `[{"row": 2, "column": 1}]`
