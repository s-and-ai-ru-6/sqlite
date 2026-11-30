-- MUTANT (R08-T043): assumes every garden row is 24 cups wide, so the second
-- row always starts at character 26 instead of just after the newline.
UPDATE "kindergarten-garden"
SET
  result = (
    WITH
      plants (p) AS (
        VALUES
          (1),
          (2),
          (1 + 25),
          (2 + 25)
      )
    SELECT
      group_concat(
        CASE SUBSTR(diagram, (unicode(student) - 65) * 2 + p, 1)
          WHEN 'G' THEN 'grass'
          WHEN 'V' THEN 'violets'
          WHEN 'C' THEN 'clover'
          WHEN 'R' THEN 'radishes'
        END
      )
    FROM
      plants
  );
