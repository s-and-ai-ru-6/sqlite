-- Invariant: The Hamming distance is only defined for sequences of equal length.
-- Unequal-length strands are invalid: set an explanatory error message and leave result NULL.
UPDATE hamming
SET
  error = 'strands must be of equal length'
WHERE
  LENGTH(strand1) != LENGTH(strand2);

-- For equal-length strands, compare characters position-by-position.
-- The recursive CTE peels each strand character-by-character from the head:
-- remaining_strand1 / remaining_strand2 track the uncompared tail,
-- while current_char1 / current_char2 hold the single character compared at each step.
UPDATE hamming
SET
  result = (
    WITH RECURSIVE
      char_pairs (remaining_strand1, remaining_strand2, current_char1, current_char2) AS (
        VALUES
          (strand1, strand2, '', '')
        UNION ALL
        SELECT
          SUBSTRING(remaining_strand1, 2),
          SUBSTRING(remaining_strand2, 2),
          SUBSTRING(remaining_strand1, 1, 1),
          SUBSTRING(remaining_strand2, 1, 1)
        FROM
          char_pairs
        WHERE
          remaining_strand1 <> ''
      )
    SELECT
      COUNT(*)
    FROM
      char_pairs
    WHERE
      current_char1 != current_char2
  )
WHERE
  LENGTH(strand1) = LENGTH(strand2);
