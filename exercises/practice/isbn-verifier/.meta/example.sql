-- Cost: O(n) in the number of rows, constant work per row.
-- An ISBN-10 is always 10 symbols (plus at most 3 dashes in valid input), so each
-- row costs a bounded number of REPLACE/SUBSTRING calls: statement 1 checks the shape
-- of every row with one GLOB; statement 2 only touches rows still NULL (the ones that
-- passed the GLOB) and sums 10 weighted digits. Measured: about 68 SQLite VM steps per
-- valid row at 1k, 10k and 100k rows; see docs/maintenance/isbn-verifier.md.
UPDATE "isbn-verifier"
SET
  result = FALSE
WHERE
  GLOB(
    '[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9X]',
    REPLACE(isbn, '-', '')
  ) = 0;

UPDATE "isbn-verifier"
SET
  result = (
    SUBSTRING(REPLACE(isbn, '-', ''), -10, 1) * 10 + SUBSTRING(REPLACE(isbn, '-', ''), -9, 1) * 9 + SUBSTRING(REPLACE(isbn, '-', ''), -8, 1) * 8 + SUBSTRING(REPLACE(isbn, '-', ''), -7, 1) * 7 + SUBSTRING(REPLACE(isbn, '-', ''), -6, 1) * 6 + SUBSTRING(REPLACE(isbn, '-', ''), -5, 1) * 5 + SUBSTRING(REPLACE(isbn, '-', ''), -4, 1) * 4 + SUBSTRING(REPLACE(isbn, '-', ''), -3, 1) * 3 + SUBSTRING(REPLACE(isbn, '-', ''), -2, 1) * 2 + IIF(
      SUBSTRING(REPLACE(isbn, '-', ''), -1, 1) = 'X',
      10,
      SUBSTRING(REPLACE(isbn, '-', ''), -1, 1)
    )
  ) % 11 = 0
WHERE
  result ISNULL;
