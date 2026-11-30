-- Alternative to .meta/example.sql: binary search over an integer interval.
-- State is a bracket [lo, hi] that always contains the root; each step halves it
-- using only multiplication and comparison (no division of the radicand).
-- Invariant: the root lies in [lo, hi]. Every x < lo has x * x < radicand and
-- hi * hi >= radicand, so the loop stops at lo = hi = the smallest x with
-- x * x >= radicand, which is the root when radicand is a perfect square.
UPDATE "square-root"
SET
  result = (
    WITH RECURSIVE
      search (lo, hi) AS (
        VALUES
          (1, radicand)
        UNION ALL
        SELECT
          IIF(
            ((lo + hi) / 2) * ((lo + hi) / 2) < radicand,
            (lo + hi) / 2 + 1,
            lo
          ),
          IIF(
            ((lo + hi) / 2) * ((lo + hi) / 2) < radicand,
            hi,
            (lo + hi) / 2
          )
        FROM
          search
        WHERE
          lo < hi
      )
    SELECT
      lo
    FROM
      search
    WHERE
      lo = hi
  );
