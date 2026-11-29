-- Alternative Approach to saddle-points using relational unnesting and window functions
UPDATE "saddle-points"
SET
  result = (
    WITH elements AS (
      SELECT
        r.key + 1 AS row_idx,
        c.key + 1 AS col_idx,
        c.value AS val,
        MAX(c.value) OVER (PARTITION BY r.key) AS row_max,
        MIN(c.value) OVER (PARTITION BY c.key) AS col_min
      FROM json_each(matrix) r,
           json_each(r.value) c
    )
    SELECT COALESCE(
      json_group_array(
        json_object('row', row_idx, 'column', col_idx)
      ),
      '[]'
    )
    FROM elements
    WHERE val = row_max AND val = col_min
  );
