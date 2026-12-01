WITH RECURSIVE alphabet(code) AS (
  SELECT UNICODE('a')
  UNION ALL
  SELECT code + 1 FROM alphabet WHERE code < UNICODE('z')
)
UPDATE pangram
SET result = NOT EXISTS (
  SELECT 1
  FROM alphabet
  WHERE INSTR(LOWER(sentence), CHAR(code)) = 0
);
