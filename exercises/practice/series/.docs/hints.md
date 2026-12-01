# Hints

## SQLite-specific guidance

- SUBSTR uses one-based indexing in SQLite.
- Contiguous slices may overlap.
- Duplicate slices must be preserved.
- Consider recursive common table expressions.
- Preserve the original order of slices.
- Validate invalid slice lengths before generating results.

## UNION versus UNION ALL

UNION ALL preserves duplicate rows.
UNION removes identical rows.

### Example 1

    SELECT '77' AS slice UNION ALL SELECT '77';

Expected output:

    77
    77

### Example 2

    SELECT '77' AS slice UNION SELECT '77';

Expected output:

    77

### Common pitfall

Removing duplicate slices may produce incorrect results.
UNION compares complete rows, not individual columns.
Recursive state can distinguish rows containing identical slices.

### Official documentation

https://www.sqlite.org/lang_select.html#compound_select_statements
