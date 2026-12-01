# Hints

## `NULL` Semantics for Unknown Codons

In SQLite, a scalar subquery that matches no rows returns `NULL`. When translating codons against a lookup table, an unrecognized codon produces `NULL` for `amino_acid`, which can be detected with `ISNULL` (or `IS NULL`).

### Micro-example

```sql
WITH dict(codon, amino_acid) AS (
  VALUES ('AUG', 'Methionine')
)
SELECT
  (SELECT amino_acid FROM dict WHERE codon = 'ZZZ') ISNULL AS is_invalid;
-- Expected output: 1
```

### Common Pitfall: `= NULL` vs `ISNULL`

Comparing with `= NULL` always evaluates to `NULL` (falsy in `WHERE` and `CASE`), never `1`:

```sql
WITH dict(codon, amino_acid) AS (
  VALUES ('AUG', 'Methionine')
)
SELECT
  (SELECT amino_acid FROM dict WHERE codon = 'ZZZ') = NULL AS wrong_check;
-- Expected output: (empty / NULL)
```

Use `IS NULL` or `ISNULL` to test for missing lookup matches. See the [SQLite `IS` / `IS NOT` expression reference](https://www.sqlite.org/lang_expr.html#isisnot).
