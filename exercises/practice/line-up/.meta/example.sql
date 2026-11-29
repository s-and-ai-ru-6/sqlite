-- Complexity Analysis & Invariants:
-- Time Complexity: O(N) where N is the number of rows in the "line-up" table.
-- Space Complexity: O(1) auxiliary space (updates are performed in-place).
--
-- For each customer record (name, number), calculating the English ordinal suffix
-- requires constant-time O(1) arithmetic modulo operations (number % 10 and number % 100)
-- and at most 3 branch evaluations in the CASE expression.
-- Special English ordinal rules:
--   - 11th, 12th, 13th take 'th' (handled by number % 100 != 11, 12, 13)
--   - numbers ending in 1 take 'st'
--   - numbers ending in 2 take 'nd'
--   - numbers ending in 3 take 'rd'
--   - all others take 'th'
-- String formatting via PRINTF executes in O(len(name) + len(number)) = O(1) bounded time.
UPDATE "line-up"
SET
  result = PRINTF(
    '%s, you are the %s customer we serve today. Thank you!',
    name,
    CASE
      WHEN number % 10 = 1
      AND number % 100 != 11 THEN number || 'st'
      WHEN number % 10 = 2
      AND number % 100 != 12 THEN number || 'nd'
      WHEN number % 10 = 3
      AND number % 100 != 13 THEN number || 'rd'
      ELSE number || 'th'
    END
  );
